---
title: Basic Connectivity Troubleshooting
vendor: multi
category: troubleshooting
tags: [connectivity, ping, traceroute, layer-3, basics]
difficulty: beginner
time_to_resolve: 10min
created_at: 2024-12-14
updated_at: 2024-12-14
last_verified: 2024-12-14
---

# Basic Connectivity Troubleshooting (101)

## Layer-by-Layer Approach

### Layer 1 - Physical
```cisco
show interface status
show interface <interface>
show cdp neighbors
```

Check for:
- Link up/down
- Speed/duplex errors
- CRC errors, input/output errors

### Layer 2 - Data Link
```cisco
show mac address-table
show vlan brief
show spanning-tree
show interfaces trunk
```

Check for:
- MAC learning
- VLAN assignment
- STP blocking

### Layer 3 - Network
```cisco
show ip interface brief
show ip route
ping <destination>
traceroute <destination>
```

Check for:
- IP addressing
- Routing table entries
- Default gateway

## Quick Diagnostics

### Ping variants
```cisco
! Extended ping
ping
Protocol [ip]: 
Target IP address: 10.0.0.1
Repeat count [5]: 100
Datagram size [100]: 1500
Timeout in seconds [2]: 
Extended commands [n]: y
Source address or interface: 10.0.0.2

! Quick large packet test
ping 10.0.0.1 size 1500 df-bit
```

### Traceroute
```cisco
traceroute 10.0.0.1
traceroute 10.0.0.1 source <interface>
```

## Common Issues Matrix

| Symptom | Likely Layer | First Check |
|---------|-------------|-------------|
| No link light | L1 | Cable, SFP |
| Link but no ping | L2/L3 | VLAN, IP, ARP |
| Intermittent | L1/L2 | Errors, duplex |
| Slow | L1-L4 | MTU, QoS, CPU |
| Asymmetric path | L3 | Routing, NAT |

## Related Topics
- [[ospf-troubleshooting]]
- [[vlan-troubleshooting]]
