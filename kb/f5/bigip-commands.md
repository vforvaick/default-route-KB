---
title: F5 BIG-IP Essential Commands
vendor: f5
category: load-balancing
tags: [f5, big-ip, ltm, load-balancer, virtual-server, pool, commands]
difficulty: intermediate
time_to_resolve: varies
created_at: 2026-01-26
updated_at: 2026-01-26
last_verified: 2026-01-26
related:
  - "[[f5-bigip-troubleshooting]]"
  - "[[f5-bigip-irules]]"
  - "[[f5-bigiq-management]]"
---

# F5 BIG-IP Essential Commands

## Overview

F5 BIG-IP is an Application Delivery Controller (ADC) providing load balancing, SSL offloading, and application acceleration.

---

## TMSH Basics (Traffic Management Shell)

### Accessing TMSH
```bash
# Enter TMSH from bash
tmsh

# Run single command from bash
tmsh list ltm virtual

# Show running config
tmsh list /ltm

# Show system status
tmsh show sys version
tmsh show sys hardware
tmsh show sys license
```

### Configuration Management
```bash
# Save configuration
tmsh save sys config

# Load default config
tmsh load sys config default

# Merge config from file
tmsh load sys config file /var/tmp/myconfig.scf merge

# Create UCS backup
tmsh save sys ucs /var/local/ucs/backup_$(date +%Y%m%d).ucs
```

---

## Virtual Server Management

### List Virtual Servers
```bash
# List all virtual servers
tmsh list ltm virtual

# Show specific virtual server
tmsh show ltm virtual vs_webapp

# Show virtual server stats
tmsh show ltm virtual vs_webapp all-properties
```

### Create Virtual Server
```bash
# Basic HTTP virtual server
tmsh create ltm virtual vs_webapp {
    destination 10.10.10.100:80
    ip-protocol tcp
    pool pool_webapp
    profiles add { http tcp }
    source-address-translation { type automap }
}

# HTTPS virtual server with SSL offload
tmsh create ltm virtual vs_webapp_ssl {
    destination 10.10.10.100:443
    ip-protocol tcp
    pool pool_webapp
    profiles add { http tcp clientssl }
    source-address-translation { type automap }
}
```

### Modify Virtual Server
```bash
# Change pool
tmsh modify ltm virtual vs_webapp pool pool_webapp_new

# Disable virtual server
tmsh modify ltm virtual vs_webapp disabled

# Enable virtual server
tmsh modify ltm virtual vs_webapp enabled

# Add persistence profile
tmsh modify ltm virtual vs_webapp persist replace-all-with { cookie }
```

### Delete Virtual Server
```bash
tmsh delete ltm virtual vs_webapp
```

---

## Pool Management

### List Pools
```bash
# List all pools
tmsh list ltm pool

# Show pool with members
tmsh show ltm pool pool_webapp members

# Show pool statistics
tmsh show ltm pool pool_webapp all-properties
```

### Create Pool
```bash
# Create pool with members
tmsh create ltm pool pool_webapp {
    monitor http
    members add {
        192.168.1.10:80 { }
        192.168.1.11:80 { }
        192.168.1.12:80 { }
    }
    load-balancing-mode round-robin
}

# Pool with priority groups
tmsh create ltm pool pool_webapp_priority {
    monitor http
    members add {
        192.168.1.10:80 { priority-group 10 }
        192.168.1.11:80 { priority-group 10 }
        192.168.1.20:80 { priority-group 5 }
    }
    min-active-members 1
}
```

### Pool Member Management
```bash
# Add member to pool
tmsh modify ltm pool pool_webapp members add { 192.168.1.13:80 }

# Remove member from pool
tmsh modify ltm pool pool_webapp members delete { 192.168.1.13:80 }

# Disable pool member (graceful)
tmsh modify ltm pool pool_webapp members modify { 192.168.1.10:80 { session user-disabled } }

# Force offline (immediate)
tmsh modify ltm pool pool_webapp members modify { 192.168.1.10:80 { state user-down } }

# Enable pool member
tmsh modify ltm pool pool_webapp members modify { 192.168.1.10:80 { session user-enabled state user-up } }
```

---

## Health Monitors

### List Monitors
```bash
tmsh list ltm monitor
tmsh list ltm monitor http
```

### Create Custom Monitor
```bash
# HTTP monitor
tmsh create ltm monitor http mon_webapp_http {
    interval 5
    timeout 16
    send "GET /health HTTP/1.1\r\nHost: webapp.local\r\n\r\n"
    recv "200 OK"
}

# HTTPS monitor
tmsh create ltm monitor https mon_webapp_https {
    interval 5
    timeout 16
    send "GET /health HTTP/1.1\r\nHost: webapp.local\r\n\r\n"
    recv "healthy"
    ssl-profile serverssl
}

# TCP half-open monitor
tmsh create ltm monitor tcp-half-open mon_tcp_quick {
    interval 3
    timeout 10
}
```

---

## SSL/TLS Management

### List SSL Profiles
```bash
tmsh list ltm profile client-ssl
tmsh list ltm profile server-ssl
```

### Import Certificate
```bash
# Import certificate
tmsh install sys crypto cert webapp_cert from-local-file /var/tmp/webapp.crt

# Import key
tmsh install sys crypto key webapp_key from-local-file /var/tmp/webapp.key
```

### Create Client SSL Profile
```bash
tmsh create ltm profile client-ssl clientssl_webapp {
    cert webapp_cert
    key webapp_key
    chain webapp_chain
    ciphers 'ECDHE+AES-GCM:ECDHE+AES:!RSA:!3DES:!RC4:!aNULL'
}
```

---

## Persistence Profiles

### Common Persistence Methods
```bash
# Source address persistence
tmsh create ltm persistence source-addr persist_source {
    timeout 300
    mask 255.255.255.255
}

# Cookie persistence
tmsh create ltm persistence cookie persist_cookie {
    cookie-name "BIGIP_PERSIST"
    expiration 0
}

# SSL session ID persistence
tmsh create ltm persistence ssl persist_ssl {
    timeout 300
}
```

---

## Network Configuration

### Self IPs
```bash
# List self IPs
tmsh list net self

# Create self IP
tmsh create net self self_internal {
    address 192.168.1.1/24
    vlan internal
    allow-service default
}
```

### VLANs
```bash
# List VLANs
tmsh list net vlan

# Create VLAN
tmsh create net vlan vlan_internal {
    interfaces add { 1.1 { untagged } }
    tag 100
}
```

### Routes
```bash
# List routes
tmsh list net route

# Create static route
tmsh create net route default_gw {
    network default
    gw 10.10.10.1
}
```

---

## High Availability

### Check HA Status
```bash
# Show failover status
tmsh show sys failover

# Show HA group status
tmsh show sys ha-group

# Show sync status
tmsh show cm sync-status
```

### Failover Commands
```bash
# Force standby (on active unit)
tmsh run sys failover standby

# Force active
tmsh run sys failover active

# Sync configuration
tmsh run cm config-sync to-group device-group-name
```

---

## Logging and Debugging

### View Logs
```bash
# LTM log
tail -f /var/log/ltm

# Audit log
tail -f /var/log/audit

# APM log
tail -f /var/log/apm
```

### Traffic Debugging
```bash
# tcpdump on interface
tcpdump -nni 1.1 host 192.168.1.10

# tcpdump on virtual server
tcpdump -nni 0.0:nnnp host 10.10.10.100

# Show connection table
tmsh show sys connection

# Show connection to specific IP
tmsh show sys connection cs-client-addr 192.168.1.100
```

---

## Quick Reference Table

| Task | Command |
|------|---------|
| Save config | `tmsh save sys config` |
| Show version | `tmsh show sys version` |
| List virtuals | `tmsh list ltm virtual` |
| List pools | `tmsh list ltm pool` |
| Pool stats | `tmsh show ltm pool pool_name` |
| Disable member | `modify pool members { ip:port { session user-disabled } }` |
| Check HA | `tmsh show sys failover` |
| Sync config | `tmsh run cm config-sync to-group group_name` |
| Create backup | `tmsh save sys ucs filename.ucs` |

---

## Related Topics
- [[f5-bigip-troubleshooting]]
- [[f5-bigip-irules]]
- [[f5-bigiq-management]]
