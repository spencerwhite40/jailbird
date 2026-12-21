"""'Home network only': reject any client that isn't loopback or on a private network.
Applies to both listeners. Remote access (VPN etc.) is a Phase 5 decision; until then the only
way in from outside is an explicitly configured CIDR."""
from __future__ import annotations

import ipaddress


def is_allowed(addr: str | None, extra_cidrs: list[str]) -> bool:
    if not addr:
        return False
    try:
        ip = ipaddress.ip_address(addr.split("%")[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if ip.is_loopback or ip.is_private or ip.is_link_local:
        # is_private also covers some reserved ranges; exclude the shared-address CGNAT block,
        # which is the ISP's network, not the home's.
        if isinstance(ip, ipaddress.IPv4Address) and ip in ipaddress.ip_network("100.64.0.0/10"):
            return any(ip in ipaddress.ip_network(c, strict=False) for c in extra_cidrs)
        return True
    return any(ip in ipaddress.ip_network(c, strict=False) for c in extra_cidrs)
