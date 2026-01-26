---
title: Infoblox Troubleshooting Guide
vendor: infoblox
category: troubleshooting
tags: [infoblox, dns, dhcp, troubleshooting, debug, logs]
difficulty: advanced
time_to_resolve: 30min
created_at: 2026-01-26
updated_at: 2026-01-26
last_verified: 2026-01-26
related:
  - "[[infoblox-dns-commands]]"
  - "[[infoblox-dhcp]]"
---

# Infoblox Troubleshooting Guide

## Common Issues Overview

| Symptom | Likely Cause | Quick Check |
|---------|--------------|-------------|
| DNS resolution fails | Zone/record missing | Check zone, verify record |
| DHCP not assigning | Scope exhausted | Check lease utilization |
| Grid sync issues | Network connectivity | Check member status |
| Slow queries | High load | Check service statistics |
| API errors | Auth/rate limiting | Verify credentials, check logs |

---

## DNS Troubleshooting

### DNS Resolution Test

**From Infoblox CLI**:
```bash
# Test forward lookup
dig @localhost server1.example.com

# Test reverse lookup
dig @localhost -x 192.168.1.10

# Query specific record type
dig @localhost example.com MX

# Trace resolution
dig @localhost server1.example.com +trace
```

**From WAPI**:
```bash
# Search for record
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?name=server1.example.com&_return_fields=name,ipv4addr,zone'
```

### Zone Issues

**Zone Not Loading**:
```bash
# CLI: Check zone status
show zone_auth

# WAPI: Check zone
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/zone_auth?fqdn=example.com&_return_fields=fqdn,zone_format,view,locked'

# Check for zone file errors
show log syslog | include named
```

**Zone Transfer Fails**:
```bash
# Check zone transfer settings
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/zone_auth/ZG5zL...?_return_fields=allow_transfer,external_secondaries'

# Test zone transfer manually
dig @ns-secondary.example.com example.com AXFR
```

### Record Not Resolving

1. **Verify record exists**:
```bash
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?name=missing.example.com'
```

2. **Check zone is loaded**:
```bash
show zone_auth example.com
```

3. **Check view assignment**:
```bash
# Record might be in different view
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?name=server1.example.com&_return_fields=name,view'
```

4. **Check TTL caching**:
```bash
# Get record with TTL
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?name=server1.example.com&_return_fields=name,ttl'

# Flush DNS cache on member
set dns_cache flush
```

---

## DHCP Troubleshooting

### Client Not Getting IP

**Step 1: Check network/scope**:
```bash
# Verify network exists
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/network?network=192.168.1.0/24'

# Check DHCP is enabled on network
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/network?network=192.168.1.0/24&_return_fields=network,options,members'
```

**Step 2: Check lease availability**:
```bash
# Check network utilization
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/network?network=192.168.1.0/24&_return_fields=network,total_hosts,used_hosts'

# List active leases
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/lease?network=192.168.1.0/24'
```

**Step 3: Check DHCP ranges**:
```bash
# List DHCP ranges
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/range?network=192.168.1.0/24'
```

**Step 4: Check for fixed address conflicts**:
```bash
# Check if MAC has fixed address
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/fixedaddress?mac=00:11:22:33:44:55'
```

### DHCP Server Logs

```bash
# CLI: View DHCP logs
show log syslog | include dhcpd

# Common log entries:
# DHCPDISCOVER - Client requesting IP
# DHCPOFFER - Server offering IP
# DHCPREQUEST - Client accepting offer
# DHCPACK - Server confirming assignment
# DHCPNAK - Server denying (ip already used, etc.)
```

### Release/Clear Lease

```bash
# Find lease by MAC
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/lease?hardware=00:11:22:33:44:55'

# Delete lease (force release)
curl -k -u admin:password \
  -X DELETE 'https://infoblox.local/wapi/v2.12/lease/ZG5zL...'
```

---

## Grid Synchronization Issues

### Check Grid Status

```bash
# CLI
show grid_status

# WAPI: List members with status
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/member?_return_fields=host_name,service_status,node_info'
```

### Member Not Syncing

1. **Check connectivity**:
```bash
# Ping between members
ping <member-ip>

# Check ports (VPN, DNS sync: typically 1194, 53)
nc -vz <member-ip> 1194
```

2. **Check grid VPN**:
```bash
# CLI on member
show grid_vpn_status
```

3. **Force sync**:
```bash
# WAPI: Request restart/sync
curl -k -u admin:password \
  -X POST 'https://infoblox.local/wapi/v2.12/grid?_function=requestrestart'
```

### Member Offline

```bash
# Check member status
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/member?_return_fields=host_name,vip_setting,service_status'

# Restart services on member (from CLI)
restart services
```

---

## API Troubleshooting

### Authentication Errors

```bash
# Test credentials
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/grid'

# If 401 Unauthorized:
# - Verify username/password
# - Check account not locked (too many failures)
# - Verify API access enabled for user
```

### Rate Limiting

```bash
# WAPI has rate limits (default: 10 req/sec per session)
# If getting 429 Too Many Requests:

# Option 1: Add delay between requests
sleep 0.1

# Option 2: Increase limit (requires admin)
# Grid properties → Security → Maximum API rate limit
```

### Object Not Found

```bash
# Error: { "Error": "AdmConDataNotFoundError" }

# Common causes:
# 1. Reference (_ref) is stale
# 2. Object was deleted
# 3. Wrong view/network view

# Re-fetch the object reference:
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?name=server1.example.com'
```

---

## Performance Issues

### High DNS Query Rate

```bash
# Check query statistics
show dns_stats

# WAPI: DNS member stats
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/member:dns?_return_fields=host_name,stat_type,statistics'
```

### Slow WAPI Responses

1. **Enable async for bulk operations**:
```bash
# Add _async=1 for long-running operations
curl -k -u admin:password \
  -X POST 'https://infoblox.local/wapi/v2.12/record:a?_async=1' \
  -d '{"name": "test.example.com", "ipv4addr": "192.168.1.100"}'
```

2. **Limit return fields**:
```bash
# Only request needed fields
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?_return_fields=name,ipv4addr'
```

3. **Use pagination**:
```bash
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/record:a?_paging=1&_max_results=100&_return_as_object=1'
```

---

## Log Analysis

### View Logs (CLI)

```bash
# Syslog (main log)
show log syslog

# Filter by service
show log syslog | include named     # DNS
show log syslog | include dhcpd     # DHCP
show log syslog | include infoblox  # Grid

# Recent entries
show log syslog | tail 100

# Search for errors
show log syslog | include error
```

### Log Files

```bash
# Main locations (if SSH access):
/var/log/syslog         # Main system log
/var/log/named.log      # DNS specific
/var/log/dhcpd.log      # DHCP specific
/infoblox/var/infoblox.log  # Grid services

# Tail live logs
tail -f /var/log/syslog | grep -i dns
```

### Audit Trail

```bash
# View audit log (who changed what)
curl -k -u admin:password \
  'https://infoblox.local/wapi/v2.12/syslog?_return_fields=audit_text,timestamp,username'
```

---

## Quick Diagnostic Commands

```bash
#!/bin/bash
# infoblox_diag.sh

INFOBLOX="https://infoblox.local"
CREDS="admin:password"

echo "=== Grid Status ==="
curl -sk -u $CREDS "$INFOBLOX/wapi/v2.12/grid?_return_fields=name,enable_gui_api_for_lan_vip"

echo "=== Member Status ==="
curl -sk -u $CREDS "$INFOBLOX/wapi/v2.12/member?_return_fields=host_name,service_status"

echo "=== DNS Stats ==="
curl -sk -u $CREDS "$INFOBLOX/wapi/v2.12/member:dns?_return_fields=host_name"

echo "=== Zone Count ==="
curl -sk -u $CREDS "$INFOBLOX/wapi/v2.12/zone_auth?_return_fields=fqdn" | jq '. | length'

echo "=== Network Count ==="
curl -sk -u $CREDS "$INFOBLOX/wapi/v2.12/network?_return_fields=network" | jq '. | length'
```

---

## Related Topics
- [[infoblox-dns-commands]]
- [[infoblox-dhcp]]
