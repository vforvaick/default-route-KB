---
title: Infoblox DNS Management Commands
vendor: infoblox
category: dns
tags: [infoblox, dns, ipam, dhcp, nios, api, commands]
difficulty: intermediate
time_to_resolve: varies
created_at: 2026-01-26
updated_at: 2026-01-26
last_verified: 2026-01-26
related:
  - "[[infoblox-troubleshooting]]"
  - "[[infoblox-dhcp]]"
---

# Infoblox DNS Management Commands

## Overview

Infoblox NIOS (Network Identity Operating System) provides DDI services:
- **DNS**: Authoritative and recursive DNS
- **DHCP**: IP address assignment
- **IPAM**: IP Address Management

---

## NIOS CLI Basics

### Accessing CLI
```bash
# SSH to Infoblox appliance
ssh admin@infoblox.local

# Enter CLI mode (from GUI)
# Maintenance → Remote Access → Enable SSH
```

### Basic System Commands
```bash
# Show system info
show status

# Show version
show version

# Show network settings
show network

# Show DNS status
show dns

# Show DHCP status
show dhcp

# Restart services
restart services
```

---

## WAPI (Web API) Essentials

### Authentication
```bash
# All WAPI requests use basic auth
curl -k -u admin:password https://infoblox.local/wapi/v2.12/...

# Check API version
curl -k -u admin:password https://infoblox.local/wapi/v2.12/?_schema
```

### Common Parameters
- `_return_fields`: Specify fields to return
- `_return_as_object=1`: Return as object (not array)
- `_max_results`: Limit results
- `_paging=1`: Enable pagination

---

## DNS Zone Management

### List DNS Zones
```bash
# List all authoritative zones
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/zone_auth'

# Filter by zone name
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/zone_auth?fqdn=example.com'
```

### Create DNS Zone
```bash
# Create forward zone
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/zone_auth \
  -d '{
    "fqdn": "newdomain.com",
    "view": "default",
    "grid_primary": [
      {"name": "infoblox.local", "stealth": false}
    ],
    "zone_format": "FORWARD"
  }'

# Create reverse zone
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/zone_auth \
  -d '{
    "fqdn": "1.168.192.in-addr.arpa",
    "view": "default",
    "grid_primary": [
      {"name": "infoblox.local"}
    ],
    "zone_format": "IPV4"
  }'
```

### Delete Zone
```bash
# Get zone reference first
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/zone_auth?fqdn=oldzone.com'

# Delete by reference
curl -k -u admin:password \
  -X DELETE 'https://infoblox.local/wapi/v2.12/zone_auth/ZG5zL...:oldzone.com/default'
```

---

## DNS Record Management

### A Records

**List A Records**
```bash
# All A records
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a'

# Filter by name
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?name=server1.example.com'

# Filter by IP
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?ipv4addr=192.168.1.10'
```

**Create A Record**
```bash
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:a \
  -d '{
    "name": "server1.example.com",
    "ipv4addr": "192.168.1.10",
    "view": "default",
    "ttl": 3600,
    "comment": "Web server"
  }'
```

**Update A Record**
```bash
# Get record reference first
REF=$(curl -sk -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?name=server1.example.com' | jq -r '.[0]._ref')

# Update IP
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X PUT "https://infoblox.local/wapi/v2.12/$REF" \
  -d '{"ipv4addr": "192.168.1.20"}'
```

**Delete A Record**
```bash
curl -k -u admin:password \
  -X DELETE "https://infoblox.local/wapi/v2.12/$REF"
```

### CNAME Records

```bash
# Create CNAME
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:cname \
  -d '{
    "name": "www.example.com",
    "canonical": "server1.example.com",
    "view": "default"
  }'

# List CNAMEs
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:cname?name~=example.com'
```

### PTR Records

```bash
# Create PTR (reverse DNS)
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:ptr \
  -d '{
    "ptrdname": "server1.example.com",
    "ipv4addr": "192.168.1.10",
    "view": "default"
  }'
```

### MX Records

```bash
# Create MX record
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:mx \
  -d '{
    "name": "example.com",
    "mail_exchanger": "mail.example.com",
    "preference": 10,
    "view": "default"
  }'
```

### TXT Records

```bash
# Create TXT record (SPF)
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:txt \
  -d '{
    "name": "example.com",
    "text": "v=spf1 mx a ip4:192.168.1.0/24 -all",
    "view": "default"
  }'
```

### SRV Records

```bash
# Create SRV record
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:srv \
  -d '{
    "name": "_ldap._tcp.example.com",
    "target": "dc01.example.com",
    "port": 389,
    "priority": 0,
    "weight": 100,
    "view": "default"
  }'
```

---

## Host Records (Combined A + PTR)

```bash
# Create host record (auto-creates A and PTR)
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:host \
  -d '{
    "name": "server1.example.com",
    "ipv4addrs": [
      {"ipv4addr": "192.168.1.10"}
    ],
    "view": "default",
    "comment": "Production server"
  }'

# Host with multiple IPs
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:host \
  -d '{
    "name": "server1.example.com",
    "ipv4addrs": [
      {"ipv4addr": "192.168.1.10"},
      {"ipv4addr": "192.168.1.11"}
    ],
    "view": "default"
  }'

# Search host records
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:host?name~=server'
```

---

## Network/IPAM Management

### List Networks
```bash
# All networks
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/network'

# Filter by CIDR
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/network?network=192.168.1.0/24'
```

### Create Network
```bash
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/network \
  -d '{
    "network": "192.168.100.0/24",
    "comment": "Development network",
    "options": [
      {"name": "routers", "value": "192.168.100.1"},
      {"name": "domain-name-servers", "value": "192.168.1.10,192.168.1.11"}
    ]
  }'
```

### Get Next Available IP
```bash
# Get next available IP from network
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST 'https://infoblox.local/wapi/v2.12/network/ZG5zL...:192.168.1.0/24/default?_function=next_available_ip' \
  -d '{"num": 1}'
```

### IP Allocation with Automatic Assignment
```bash
# Create host with next available IP
curl -k -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://infoblox.local/wapi/v2.12/record:host \
  -d '{
    "name": "newserver.example.com",
    "ipv4addrs": [
      {"ipv4addr": {"_object_function": "next_available_ip", "_object": "network/ZG5zL...", "_result_field": "ips", "_parameters": {"num": 1}}}
    ],
    "view": "default"
  }'
```

---

## Grid and Member Management

### View Grid Members
```bash
# List grid members
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/member'

# Member DNS status
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/member:dns'
```

### Grid Operations
```bash
# Restart DNS service on member
curl -k -u admin:password \
  -X POST 'https://infoblox.local/wapi/v2.12/grid:dns?_function=restartservices' \
  -d '{"member_order": "SIMULTANEOUSLY", "service_option": "DNS"}'

# Force sync
curl -k -u admin:password \
  -X POST 'https://infoblox.local/wapi/v2.12/grid?_function=requestrestart'
```

---

## Search Operations

### Search Across Record Types
```bash
# Search by IP across all types
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/search?address=192.168.1.10'

# Search by name pattern
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/allrecords?name~=server'
```

### Regex Search
```bash
# Use ~= for contains, ~:= for regex
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?name~:=^web[0-9]+\.example\.com$'
```

---

## Bulk Operations

### CSV Import
```bash
# Upload CSV file
curl -k -u admin:password \
  -H "Content-Type: text/csv" \
  -X POST 'https://infoblox.local/wapi/v2.12/fileop?_function=uploadinit' \
  -d '@hostrecords.csv'

# Start import
curl -k -u admin:password \
  -X POST 'https://infoblox.local/wapi/v2.12/fileop?_function=csv_import' \
  -d '{
    "action": "INSERT",
    "on_error": "STOP"
  }'
```

### Export
```bash
# Export zone to file
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/zone_auth/ZG5zL...?_return_fields=zone_file' \
  > zone_export.txt
```

---

## Quick Reference

| Task | WAPI Endpoint | Method |
|------|---------------|--------|
| List zones | `/wapi/v2.12/zone_auth` | GET |
| Create A record | `/wapi/v2.12/record:a` | POST |
| Create host | `/wapi/v2.12/record:host` | POST |
| List networks | `/wapi/v2.12/network` | GET |
| Next available IP | `/wapi/v2.12/network/{ref}?_function=next_available_ip` | POST |
| Search by IP | `/wapi/v2.12/search?address=IP` | GET |
| Restart DNS | `/wapi/v2.12/grid:dns?_function=restartservices` | POST |

---

## Related Topics
- [[infoblox-troubleshooting]]
- [[infoblox-dhcp]]
