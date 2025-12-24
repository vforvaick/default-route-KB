---
title: OSPF Troubleshooting Guide
vendor: cisco
category: troubleshooting
tags: [ospf, troubleshooting, layer-3, adjacency]
difficulty: intermediate
time_to_resolve: 15min
created_at: 2024-12-14
updated_at: 2024-12-14
last_verified: 2024-12-14
related:
  - "[[ospf-commands]]"
  - "[[ospf-neighbor-states]]"
---

# OSPF Troubleshooting Guide

## Common Issues

### 1. Neighbor Not Forming

**Symptoms**: Neighbors stuck in INIT or 2-WAY state

**Quick Commands**:
```cisco
show ip ospf neighbor
show ip ospf interface brief
debug ip ospf adj
```

**Troubleshooting Steps**:

1. **Verify basic connectivity**
   ```cisco
   ping <neighbor-ip>
   ```

2. **Check OSPF timers match**
   ```cisco
   show ip ospf interface <interface>
   ```
   - Hello interval must match (default 10s)
   - Dead interval must match (default 40s)

3. **Verify area configuration**
   ```cisco
   show ip ospf
   show running-config | section router ospf
   ```
   - Both routers must be in same area
   - Area type must match (stub, NSSA, etc.)

4. **Check MTU**
   ```cisco
   show interface <interface>
   ```
   - MTU mismatch causes EXSTART/EXCHANGE stuck

5. **Verify authentication**
   ```cisco
   show ip ospf interface <interface>
   ```

| Issue | Check Command | Fix |
|-------|--------------|-----|
| Timer mismatch | `show ip ospf interface` | Match timers |
| MTU mismatch | `show interface` | Match MTU |
| ACL blocking | `show access-lists` | Allow protocol 89 |
| Passive interface | `show ip ospf interface` | Remove passive |
| Area mismatch | `show ip ospf` | Correct area config |

### 2. Routes Not in Routing Table

**Symptoms**: OSPF routes missing from `show ip route`

**Check**:
```cisco
show ip ospf database
show ip route ospf
show ip protocols
```

**Common Causes**:
- Distribute-list filtering
- Route-map blocking
- Administrative distance issue
- Summarization hiding specific routes

### 3. OSPF Flapping

**Symptoms**: Neighbors constantly going up/down

**Check**:
```cisco
show logging | include OSPF
show ip ospf neighbor
show interface <interface> | include error
```

**Common Causes**:
- Interface flapping (physical layer)
- CPU spikes causing hello drops
- Aggressive timers
- Duplex mismatch

## Related Topics
- [[ospf-commands]]
- [[connectivity-101]]
