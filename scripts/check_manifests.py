"""Offline contract checks for the starter Deployment and Service."""
import json
from pathlib import Path

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def valid_port(value):
    return type(value) is int and 1 <= value <= 65535

def validate(workload):
    items = workload["items"]
    require(len(items) == 2, "Expected one Deployment and one Service")
    by_kind = {item["kind"]: item for item in items}
    require(set(by_kind) == {"Deployment", "Service"}, "Unexpected resource kinds")
    deployment = by_kind["Deployment"]
    service = by_kind["Service"]
    spec = deployment["spec"]
    labels = spec["template"]["metadata"]["labels"]
    for selector in (spec["selector"]["matchLabels"], service["spec"]["selector"]):
        require(bool(selector) and all(labels.get(key) == value for key, value in selector.items()),
                "Selector does not match pod labels")
    require(deployment["metadata"]["namespace"] == service["metadata"]["namespace"], "Namespace mismatch")
    require(service["spec"]["type"] == "ClusterIP", "Service must stay internal")
    containers = spec["template"]["spec"]["containers"]
    require(bool(containers), "Deployment must contain at least one container")
    require(all(container.get("ports") for container in containers), "Container ports must not be empty")
    require(all(valid_port(port.get("containerPort")) for container in containers for port in container["ports"]),
            "Container port must be an integer from 1 to 65535")
    names = {port["name"] for container in containers for port in container["ports"] if "name" in port}
    numbers = {port["containerPort"] for container in containers for port in container["ports"]}
    service_ports = service["spec"].get("ports", [])
    require(bool(service_ports), "Service ports must not be empty")
    for port in service_ports:
        require(valid_port(port.get("port")), "Service port must be an integer from 1 to 65535")
        target = port.get("targetPort", port.get("port"))
        require((isinstance(target, str) and target in names) or
                (type(target) is int and target in numbers),
                "Service port mismatch")
    for container in containers:
        require("readinessProbe" in container and "livenessProbe" in container, "Missing health probes")
        ports = container["ports"]
        valid_ports = {port["containerPort"] for port in ports}
        valid_ports.update(port["name"] for port in ports if "name" in port)
        for probe_name in ("readinessProbe", "livenessProbe"):
            http = container[probe_name].get("httpGet", {})
            target = http.get("port")
            require((isinstance(target, str) or valid_port(target)) and target in valid_ports, f"{probe_name} HTTP port mismatch")
        resources = container.get("resources", {})
        for bound in ("requests", "limits"):
            values = resources.get(bound, {})
            require(all(values.get(name) for name in ("cpu", "memory")), "Missing resource bounds")

def main():
    path = Path(__file__).resolve().parents[1] / "k8s" / "workload.json"
    validate(json.loads(path.read_text(encoding="utf-8")))
    print("Starter workload contract checks passed")

if __name__ == "__main__":
    main()
