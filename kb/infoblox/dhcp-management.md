---
title: Infoblox DHCP Management
vendor: infoblox
category: dhcp
tags: [infoblox, dhcp, ipam, lease, scope, options]
difficulty: intermediate
time_to_resolve: varies
created_at: 2026-01-26
updated_at: 2026-01-26
last_verified: 2026-01-26
related:
  - "[[infoblox-dns-commands]]"
  - "[[infoblox-troubleshooting]]"
---

# Infoblox DHCP Management

## Overview

Infoblox provides integrated DHCP services with:
- Dynamic IP allocation
- Fixed address reservations
- DHCP options (routers, DNS, etc.)
- Lease management
- Failover/HA support

---

## Network and Range Management

### Create Network with DHCP

```bash
# Create network with DHCP enabled
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/network \
  -d '{
    "network": "192.168.10.0/24",
    "comment": "Office LAN",
    "options": [
      {"name": "routers", "value": "192.168.10.1"},
      {"name": "domain-name-servers", "value": "192.168.1.10,192.168.1.11"},
      {"name": "domain-name", "value": "example.com"}
    ],
    "members": [
      {"_struct": "dhcpmember", "ipv4addr": "192.168.1.50", "name": "infoblox.local"}
    ]
  }'
```

### Create DHCP Range

```bash
# Create range within network
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/range \
  -d '{
    "network": "192.168.10.0/24",
    "start_addr": "192.168.10.100",
    "end_addr": "192.168.10.200",
    "server_association_type": "MEMBER",
    "member": {"_struct": "dhcpmember", "ipv4addr": "192.168.1.50", "name": "infoblox.local"}
  }'
```

### List Ranges

```bash
# List all ranges
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/range'

# Filter by network
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/range?network=192.168.10.0/24'
```

### Modify Range

```bash
# Get range reference
REF=$(curl -sk -u admin:password \
  'https://infoblox.local/wapi/v2.12/range?start_addr=192.168.10.100' | jq -r '.[0]._ref')

# Expand range
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X PUT "https://infoblox.local/wapi/v2.12/$REF" \
  -d '{"end_addr": "192.168.10.250"}'
```

---

## DHCP Options

### Standard DHCP Options

| Option Code | Name | Example Value |
|-------------|------|---------------|
| 3 | routers | 192.168.10.1 |
| 6 | domain-name-servers | 192.168.1.10,192.168.1.11 |
| 15 | domain-name | example.com |
| 42 | ntp-servers | 192.168.1.5 |
| 44 | netbios-name-servers | 192.168.1.20 |
| 66 | tftp-server-name | 192.168.1.30 |
| 67 | bootfile-name | pxelinux.0 |

### Set Options on Network

```bash
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X PUT "https://infoblox.local/wapi/v2.12/network/ZG5zL..." \
  -d '{
    "options": [
      {"name": "routers", "value": "192.168.10.1"},
      {"name": "domain-name-servers", "value": "192.168.1.10"},
      {"name": "domain-name", "value": "example.com"},
      {"name": "ntp-servers", "value": "192.168.1.5"},
      {"name": "dhcp-lease-time", "value": "86400"}
    ]
  }'
```

### Set Options on Range

```bash
# Override network options at range level
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X PUT "https://infoblox.local/wapi/v2.12/range/ZG5zL..." \
  -d '{
    "options": [
      {"name": "routers", "value": "192.168.10.254"}
    ],
    "use_options": true
  }'
```

---

## Fixed Addresses (Reservations)

### Create Fixed Address

```bash
# Fixed address by MAC
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/fixedaddress \
  -d '{
    "ipv4addr": "192.168.10.50",
    "mac": "00:11:22:33:44:55",
    "name": "printer-reception",
    "comment": "Reception printer",
    "options": [
      {"name": "routers", "value": "192.168.10.1"}
    ]
  }'
```

### List Fixed Addresses

```bash
# All fixed addresses
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/fixedaddress'

# By MAC
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/fixedaddress?mac=00:11:22:33:44:55'

# By network
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/fixedaddress?network=192.168.10.0/24'
```

### Update Fixed Address

```bash
# Change IP
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X PUT "https://infoblox.local/wapi/v2.12/fixedaddress/ZG5zL..." \
  -d '{"ipv4addr": "192.168.10.51"}'
```

### Delete Fixed Address

```bash
curl -k -u admin:password \
  -X DELETE "https://infoblox.local/wapi/v2.12/fixedaddress/ZG5zL..."
```

---

## Lease Management

### View Leases

```bash
# All active leases
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/lease'

# Leases in specific network
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/lease?network=192.168.10.0/24'

# Lease by MAC
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/lease?hardware=00:11:22:33:44:55'

# Lease by IP
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/lease?address=192.168.10.150'
```

### Lease Details

```bash
# Get lease with details
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/lease?address=192.168.10.150&_return_fields=address,hardware,starts,ends,binding_state,client_hostname'
```

### Clear/Delete Lease

```bash
# Force clear lease (client must renew)
curl -k -u admin:password \
  -X DELETE "https://infoblox.local/wapi/v2.12/lease/ZG5zL..."
```

### Convert Lease to Fixed

```bash
# Get lease info
LEASE=$(curl -sk -u admin:password \
  'https://infoblox.local/wapi/v2.12/lease?address=192.168.10.150&_return_fields=address,hardware')

IP=$(echo $LEASE | jq -r '.[0].address')
MAC=$(echo $LEASE | jq -r '.[0].hardware')

# Create fixed address
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/fixedaddress \
  -d "{\"ipv4addr\": \"$IP\", \"mac\": \"$MAC\"}"
```

---

## DHCP Failover

### Configure Failover Association

```bash
# Create failover association
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/dhcpfailover \
  -d '{
    "name": "fo-pair-1",
    "primary": "192.168.1.50",
    "secondary": "192.168.1.51",
    "primary_server_type": "SERVER",
    "secondary_server_type": "SERVER",
    "split": 128,
    "max_response_delay": 60,
    "max_unacked_updates": 10,
    "mclt": 3600,
    "load_balance_split": 128
  }'
```

### Assign Failover to Range

```bash
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X PUT "https://infoblox.local/wapi/v2.12/range/ZG5zL..." \
  -d '{
    "server_association_type": "FAILOVER",
    "failover_association": "fo-pair-1"
  }'
```

### Check Failover Status

```bash
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/dhcpfailover?_return_fields=name,primary,secondary,primary_state,secondary_state'
```

---

## Exclusions

### Exclude IPs from Range

```bash
# Add exclusion range
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X PUT "https://infoblox.local/wapi/v2.12/range/ZG5zL..." \
  -d '{
    "exclude": [
      {"start_address": "192.168.10.120", "end_address": "192.168.10.130"}
    ]
  }'
```

---

## Network Utilization

### Check Network Usage

```bash
# Get utilization
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/network?network=192.168.10.0/24&_return_fields=network,total_hosts,used_hosts'

# Alternative: IPAM statistics
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/ipamstatistics?network=192.168.10.0/24'
```

### Find Available IPs

```bash
# Get next N available IPs
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST "https://infoblox.local/wapi/v2.12/network/ZG5zL...?_function=next_available_ip" \
  -d '{"num": 5}'
```

---

## Quick Reference

| Task | API Endpoint | Method |
|------|--------------|--------|
| Create network | `/wapi/v2.12/network` | POST |
| Create range | `/wapi/v2.12/range` | POST |
| Create fixed addr | `/wapi/v2.12/fixedaddress` | POST |
| View leases | `/wapi/v2.12/lease` | GET |
| Clear lease | `/wapi/v2.12/lease/{ref}` | DELETE |
| Next available IP | `/wapi/v2.12/network/{ref}?_function=next_available_ip` | POST |
| Failover status | `/wapi/v2.12/dhcpfailover` | GET |

---

## CLI Commands

```bash
# Show DHCP status
show dhcp

# Show DHCP statistics
show dhcp_stats

# Restart DHCP service
restart service dhcp

# View DHCP log
show log syslog | include dhcpd
```

---

## Related Topics
- [[infoblox-dns-commands]]
- [[infoblox-troubleshooting]]
