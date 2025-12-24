---
title: OSPF Commands Reference
vendor: cisco
category: routing
tags: [ospf, layer-3, routing, igp]
difficulty: beginner
created_at: 2024-12-14
updated_at: 2024-12-14
last_verified: 2024-12-14
related:
  - "[[ospf-troubleshooting]]"
  - "[[bgp-commands]]"
---

# OSPF Commands Reference

## Show Commands

### Basic status
```cisco
show ip ospf
show ip ospf neighbor
show ip ospf neighbor detail
show ip ospf interface brief
```

### Routing information
```cisco
show ip route ospf
show ip ospf database
show ip ospf database summary
```

### Interface details
```cisco
show ip ospf interface <interface>
show ip protocols
```

## Configuration Commands

### Enable OSPF
```cisco
router ospf <process-id>
  router-id <x.x.x.x>
  network <network> <wildcard> area <area-id>
```

### Interface-level config
```cisco
interface <interface>
  ip ospf <process-id> area <area-id>
  ip ospf cost <cost>
  ip ospf priority <0-255>
  ip ospf hello-interval <seconds>
  ip ospf dead-interval <seconds>
```

### Passive interface
```cisco
router ospf <process-id>
  passive-interface default
  no passive-interface <interface>
```

## Debug Commands

```cisco
debug ip ospf adj
debug ip ospf events
debug ip ospf packet
undebug all
```

## Quick Tips

| Task | Command |
|------|---------|
| Check neighbors | `show ip ospf neighbor` |
| Check routes | `show ip route ospf` |
| Check database | `show ip ospf database` |
| Verify interface | `show ip ospf interface <int>` |

## Related Topics
- [[ospf-troubleshooting]]
- [[bgp-commands]]
- [[routing-protocol-comparison]]
