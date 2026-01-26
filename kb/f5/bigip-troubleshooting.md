---
title: F5 BIG-IP Troubleshooting Guide
vendor: f5
category: troubleshooting
tags: [f5, big-ip, troubleshooting, ltm, debug, connectivity]
difficulty: advanced
time_to_resolve: 30min
created_at: 2026-01-26
updated_at: 2026-01-26
last_verified: 2026-01-26
related:
  - "[[f5-bigip-commands]]"
  - "[[f5-bigip-irules]]"
---

# F5 BIG-IP Troubleshooting Guide

## Common Issues Overview

| Symptom | Likely Cause | Quick Check |
|---------|--------------|-------------|
| Virtual not responding | Pool down or no members | `show ltm pool pool_name` |
| Intermittent failures | Health monitor flapping | `show ltm pool members` |
| SSL errors | Certificate mismatch | Check client-ssl profile |
| Slow response | Persistence issues | Check connection table |
| One member getting all traffic | Load balancing mode | Verify LB algorithm |

---

## Virtual Server Not Responding

### Step 1: Verify Virtual Server Status
```bash
# Check virtual server status
tmsh show ltm virtual vs_name

# Look for:
# - Availability: available (green)
# - State: enabled
# - Current connections
```

### Step 2: Check Pool Status
```bash
# Check pool health
tmsh show ltm pool pool_name members

# Each member should show:
# - State: up
# - Session: enabled
# - Monitor: up
```

### Step 3: Verify Network Path
```bash
# From BIG-IP, test reach to backend
ping 192.168.1.10

# Test specific port
nc -vz 192.168.1.10 80

# Check routing
tmsh show net route
```

### Step 4: Check Connections
```bash
# Show active connections
tmsh show sys connection cs-server-addr 192.168.1.10

# Watch connections real-time
watch -n1 'tmsh show sys connection | grep 192.168.1.10'
```

---

## Pool Member Issues

### Member Marked Down

**Symptom**: Pool member shows "down" status

**Diagnosis**:
```bash
# Check member status detail
tmsh show ltm pool pool_name members field-fmt

# Check monitor results
tmsh show ltm pool pool_name members all-properties

# Test monitor manually
curl -I http://192.168.1.10:80/health
```

**Common Causes**:
1. Backend service not running
2. Firewall blocking health check
3. Monitor send/receive string mismatch
4. Network connectivity issue

**Resolution**:
```bash
# If backend is healthy, check monitor config
tmsh list ltm monitor http mon_name

# Verify send/receive strings match actual response
# Test with curl:
curl -v http://192.168.1.10:80/health

# Temporarily use TCP monitor to isolate issue
tmsh modify ltm pool pool_name monitor tcp
```

### Member Disabled vs Forced Offline

| State | Session | Description |
|-------|---------|-------------|
| Enabled | user-enabled | Normal operation |
| Disabled | user-disabled | Graceful drain (no new connections) |
| Forced Offline | user-down | Immediate removal |

```bash
# Check current state
tmsh list ltm pool pool_name members

# Re-enable member
tmsh modify ltm pool pool_name members modify { 
    192.168.1.10:80 { session user-enabled state user-up } 
}
```

---

## SSL/TLS Issues

### Certificate Errors

**Symptom**: Clients receive SSL errors

```bash
# Check certificate details
tmsh list ltm profile client-ssl clientssl_name

# Verify cert chain
openssl s_client -connect 10.10.10.100:443 -servername webapp.local

# Check certificate expiry
tmsh show sys crypto cert webapp_cert

# View certificate details
openssl x509 -in /config/filestore/files_d/Common_d/certificate_d/:Common:webapp_cert.crt_* -text -noout
```

### SSL Handshake Failures

**Debug SSL**:
```bash
# Enable SSL debug
tmsh modify sys db log.ssl.level value debug

# Watch log
tail -f /var/log/ltm | grep -i ssl

# Disable debug after (important!)
tmsh modify sys db log.ssl.level value warning
```

### Cipher Mismatch

```bash
# Check configured ciphers
tmsh list ltm profile client-ssl clientssl_name ciphers

# Test specific cipher
openssl s_client -connect 10.10.10.100:443 -cipher ECDHE-RSA-AES256-GCM-SHA384
```

---

## Performance Issues

### High CPU

```bash
# Check CPU usage
tmsh show sys cpu

# Check TMM (Traffic Management Microkernel) usage
tmsh show sys tmm-info

# Identify high-traffic virtual servers
tmsh show ltm virtual | grep -E "Bits|Pkts"

# Check for iRule performance issues
tmsh show ltm rule all | grep -E "Executions|Failures"
```

### Memory Issues

```bash
# Check memory usage
tmsh show sys memory

# Check connection table size
tmsh show sys connection count

# Check persistence records
tmsh show ltm persistence persist-records
```

### Connection Issues

```bash
# Check max connections on virtual
tmsh list ltm virtual vs_name connection-limit

# Check current connections
tmsh show ltm virtual vs_name all-properties | grep -i connection

# Check for connection resets
netstat -s | grep -i reset
```

---

## High Availability Issues

### Sync Problems

**Symptom**: Config out of sync between devices

```bash
# Check sync status
tmsh show cm sync-status

# View sync differences
tmsh show cm device-group all

# Force sync
tmsh run cm config-sync to-group device-group-name

# If sync fails, check connectivity
ping <peer-management-ip>
ping <peer-self-ip>
```

### Unexpected Failover

```bash
# Check failover status
tmsh show sys failover

# Check HA group status
tmsh show sys ha-group

# Review failover log
grep -i failover /var/log/ltm

# Check network failover settings
tmsh list cm device
```

---

## iRule Troubleshooting

### Debug iRules
```bash
# Add logging to iRule (temporary)
when HTTP_REQUEST {
    log local0. "Client: [IP::client_addr] Host: [HTTP::host] URI: [HTTP::uri]"
}

# View iRule logs
tail -f /var/log/ltm | grep -i irule

# Check iRule statistics
tmsh show ltm rule rule_name
```

### iRule Performance

```bash
# Check iRule execution stats
tmsh show ltm rule all field-fmt

# Look for:
# - Avg cycles (should be < 10000)
# - Failures (should be 0)
# - Aborts (should be 0)
```

---

## Network Troubleshooting

### Packet Tracing
```bash
# Capture traffic on client side
tcpdump -nni external host 203.0.113.100 -w /var/tmp/capture.pcap

# Capture traffic on server side  
tcpdump -nni internal host 192.168.1.10 -w /var/tmp/server.pcap

# Capture on specific virtual (0.0 = all VLANs)
tcpdump -nni 0.0:nnnp host 10.10.10.100

# View capture
tcpdump -r /var/tmp/capture.pcap -nn
```

### Connection Tracking
```bash
# Show all connections
tmsh show sys connection

# Filter by client IP
tmsh show sys connection cs-client-addr 203.0.113.100

# Filter by server IP
tmsh show sys connection cs-server-addr 192.168.1.10

# Show connection details
tmsh show sys connection all-properties
```

---

## Quick Diagnostic Script

```bash
#!/bin/bash
# quick_diag.sh - Quick F5 diagnostic

echo "=== System Status ==="
tmsh show sys version
tmsh show sys failover

echo "=== Virtual Servers ==="
tmsh show ltm virtual | grep -E "^Ltm|Availability"

echo "=== Pools ==="
tmsh show ltm pool | grep -E "^Ltm|Availability"

echo "=== Recent Logs ==="
tail -20 /var/log/ltm

echo "=== CPU/Memory ==="
tmsh show sys cpu | head -10
tmsh show sys memory | grep "TMM Memory"
```

---

## Related Topics
- [[f5-bigip-commands]]
- [[f5-bigip-irules]]
- [[f5-bigiq-management]]
