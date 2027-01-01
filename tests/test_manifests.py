import copy
import json
from pathlib import Path
import unittest

from scripts.check_manifests import validate


class ManifestContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "k8s" / "workload.json"
        cls.workload = json.loads(path.read_text(encoding="utf-8"))

    def setUp(self):
        self.sample = copy.deepcopy(self.workload)
        self.deployment, self.service = self.sample["items"]

    def test_valid(self):
        validate(self.sample)

    def test_wrong_deployment_selector(self):
        self.deployment["spec"]["selector"]["matchLabels"] = {"app": "wrong"}
        with self.assertRaisesRegex(SystemExit, "Selector"):
            validate(self.sample)

    def test_missing_liveness_probe(self):
        del self.deployment["spec"]["template"]["spec"]["containers"][0]["livenessProbe"]
        with self.assertRaisesRegex(SystemExit, "Missing health probes"):
            validate(self.sample)

    def test_wrong_selector(self):
        self.service["spec"]["selector"] = {"app": "wrong"}
        with self.assertRaisesRegex(SystemExit, "Selector"):
            validate(self.sample)

    def test_port_mismatch(self):
        self.service["spec"]["ports"][0]["targetPort"] = "missing"
        with self.assertRaisesRegex(SystemExit, "Service port mismatch"):
            validate(self.sample)

    def test_numeric_target_port(self):
        self.service["spec"]["ports"][0]["targetPort"] = 80
        validate(self.sample)

    def test_wrong_numeric_target_port(self):
        self.service["spec"]["ports"][0]["targetPort"] = 8080
        with self.assertRaisesRegex(SystemExit, "Service port mismatch"):
            validate(self.sample)

    def test_unnamed_container_port(self):
        container = self.deployment["spec"]["template"]["spec"]["containers"][0]
        del container["ports"][0]["name"]
        for name in ("readinessProbe", "livenessProbe"):
            container[name]["httpGet"]["port"] = 80
        self.service["spec"]["ports"][0]["targetPort"] = 80
        validate(self.sample)

    def test_default_target_port(self):
        del self.service["spec"]["ports"][0]["targetPort"]
        validate(self.sample)

    def test_public_service(self):
        self.service["spec"]["type"] = "LoadBalancer"
        with self.assertRaisesRegex(SystemExit, "Service must stay internal"):
            validate(self.sample)

    def test_namespace_mismatch(self):
        self.service["metadata"]["namespace"] = "wrong"
        with self.assertRaisesRegex(SystemExit, "Namespace mismatch"):
            validate(self.sample)

    def test_missing_probe(self):
        del self.deployment["spec"]["template"]["spec"]["containers"][0]["readinessProbe"]
        with self.assertRaisesRegex(SystemExit, "Missing health probes"):
            validate(self.sample)

    def test_wrong_probe_port(self):
        container = self.deployment["spec"]["template"]["spec"]["containers"][0]
        for name in ("readinessProbe", "livenessProbe"):
            with self.subTest(probe=name):
                original = container[name]["httpGet"]["port"]
                container[name]["httpGet"]["port"] = "missing"
                with self.assertRaisesRegex(SystemExit, "HTTP port mismatch"):
                    validate(self.sample)
                container[name]["httpGet"]["port"] = original

    def test_numeric_probe_port(self):
        container = self.deployment["spec"]["template"]["spec"]["containers"][0]
        container["readinessProbe"]["httpGet"]["port"] = 80
        validate(self.sample)

    def test_empty_service_ports(self):
        self.service["spec"]["ports"] = []
        with self.assertRaisesRegex(SystemExit, "Service ports must not be empty"):
            validate(self.sample)

    def test_empty_container_ports(self):
        self.deployment["spec"]["template"]["spec"]["containers"][0]["ports"] = []
        with self.assertRaisesRegex(SystemExit, "Container ports must not be empty"):
            validate(self.sample)

    def test_empty_container_list(self):
        self.deployment["spec"]["template"]["spec"]["containers"] = []
        with self.assertRaisesRegex(SystemExit, "Deployment must contain"):
            validate(self.sample)

    def test_empty_resource_bounds(self):
        self.deployment["spec"]["template"]["spec"]["containers"][0]["resources"] = {
            "requests": {}, "limits": {}
        }
        with self.assertRaisesRegex(SystemExit, "Missing resource bounds"):
            validate(self.sample)

    def test_invalid_container_port_numbers(self):
        port = self.deployment["spec"]["template"]["spec"]["containers"][0]["ports"][0]
        for value in (0, -1, 65536, True, "80"):
            with self.subTest(port=value):
                port["containerPort"] = value
                with self.assertRaisesRegex(SystemExit, "Container port must be an integer"):
                    validate(self.sample)

    def test_invalid_service_port_numbers(self):
        port = self.service["spec"]["ports"][0]
        for value in (0, -1, 65536, False, "80"):
            with self.subTest(port=value):
                port["port"] = value
                with self.assertRaisesRegex(SystemExit, "Service port must be an integer"):
                    validate(self.sample)

    def test_boolean_probe_port_is_rejected(self):
        container = self.deployment["spec"]["template"]["spec"]["containers"][0]
        container["ports"][0]["containerPort"] = 1
        container["readinessProbe"]["httpGet"]["port"] = True
        with self.assertRaisesRegex(SystemExit, "HTTP port mismatch"):
            validate(self.sample)


if __name__ == "__main__":
    unittest.main()
