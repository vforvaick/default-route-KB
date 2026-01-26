---
title: F5 BIG-IQ Centralized Management
vendor: f5
category: management
tags: [f5, big-iq, centralized-management, device-discovery, license-management]
difficulty: intermediate
time_to_resolve: varies
created_at: 2026-01-26
updated_at: 2026-01-26
last_verified: 2026-01-26
related:
  - "[[f5-bigip-commands]]"
  - "[[f5-bigip-troubleshooting]]"
---

# F5 BIG-IQ Centralized Management

## Overview

F5 BIG-IQ is a centralized management platform for multiple BIG-IP devices, providing:
- Device discovery and management
- Centralized configuration management
- License pooling and assignment
- Analytics and reporting
- Application templates (AS3, DO)

---

## Device Management

### Device Discovery

1. **Navigate to**: Devices → BIG-IP DEVICES
2. **Click**: Add Device
3. **Enter**:
   - IP Address: Management IP of BIG-IP
   - Username: Admin credentials
   - Cluster Display Name (optional)

**Via API**:
```bash
# Discover device
curl -sk -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://bigiq.local/mgmt/cm/global/tasks/device-discovery \
  -d '{
    "deviceReference": {
      "address": "10.10.10.50",
      "userName": "admin",
      "password": "admin123",
      "rootUser": "root",
      "rootPassword": "root123"
    },
    "moduleList": [
      {"module": "adc_core"},
      {"module": "firewall"}
    ],
    "automaticallyUpdateFramework": true
  }'
```

### Import Services

After discovery, import services:
- **LTM** (Local Traffic Manager)
- **ASM** (Application Security Manager)
- **AFM** (Advanced Firewall Manager)
- **APM** (Access Policy Manager)
- **DNS** (formerly GTM)

```bash
# Import LTM configuration
curl -sk -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://bigiq.local/mgmt/cm/global/tasks/device-import \
  -d '{
    "deviceReference": {
      "link": "https://localhost/mgmt/cm/system/machineid-resolver/device-id"
    },
    "moduleList": [
      {"module": "adc_core"}
    ],
    "conflictPolicy": "USE_BIGIP"
  }'
```

---

## Configuration Management

### View Managed Objects

```bash
# List virtual servers across all devices
curl -sk -u admin:password \
  https://bigiq.local/mgmt/cm/adc-core/working-config/ltm/virtual

# List pools
curl -sk -u admin:password \
  https://bigiq.local/mgmt/cm/adc-core/working-config/ltm/pool

# List nodes
curl -sk -u admin:password \
  https://bigiq.local/mgmt/cm/adc-core/working-config/ltm/node
```

### Create Deployment

1. **Make changes** in BIG-IQ (GUI or API)
2. **Create evaluation**
3. **Deploy** to target device(s)

```bash
# Create deployment task
curl -sk -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://bigiq.local/mgmt/cm/adc-core/tasks/deploy-configuration \
  -d '{
    "name": "Deploy virtual server changes",
    "deviceReferences": [
      {"link": "https://localhost/mgmt/cm/device-resolver/device-group/cm-adccore-allbigipDevices/devices/<device-id>"}
    ],
    "deploymentDeviceScope": "SELECTED_DEVICES"
  }'
```

---

## License Management

### License Pools

BIG-IQ can manage license pools for:
- **RegKey Pools**: Traditional registration keys
- **Utility Pools**: Pay-as-you-go licenses
- **Volume Pools**: Subscription-based

### View License Pools

```bash
# List license pools
curl -sk -u admin:password \
  https://bigiq.local/mgmt/cm/device/licensing/pool/regkey/licenses
```

### Assign License to Device

```bash
# Assign license from pool
curl -sk -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://bigiq.local/mgmt/cm/device/licensing/pool/regkey/licenses/<pool-id>/offerings/<offering-id>/members \
  -d '{
    "deviceReference": {
      "link": "https://localhost/mgmt/shared/resolver/device-groups/cm-bigip-allBigIpDevices/devices/<device-id>"
    }
  }'
```

### Revoke License

```bash
# Revoke license
curl -sk -u admin:password \
  -X DELETE https://bigiq.local/mgmt/cm/device/licensing/pool/regkey/licenses/<pool-id>/offerings/<offering-id>/members/<member-id>
```

---

## AS3 (Application Services 3)

AS3 provides declarative configuration for BIG-IP through BIG-IQ.

### Deploy AS3 Declaration

```bash
curl -sk -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://bigiq.local/mgmt/shared/appsvcs/declare?async=true \
  -d '{
    "class": "AS3",
    "action": "deploy",
    "declaration": {
      "class": "ADC",
      "schemaVersion": "3.0.0",
      "id": "webapp-declaration",
      "Tenant_A": {
        "class": "Tenant",
        "webapp": {
          "class": "Application",
          "service": {
            "class": "Service_HTTP",
            "virtualAddresses": ["10.10.10.100"],
            "pool": "web_pool"
          },
          "web_pool": {
            "class": "Pool",
            "members": [
              {
                "serverAddresses": ["192.168.1.10", "192.168.1.11"],
                "servicePort": 80
              }
            ]
          }
        }
      }
    },
    "targetHost": "10.10.10.50"
  }'
```

### View AS3 Declarations

```bash
curl -sk -u admin:password \
  https://bigiq.local/mgmt/shared/appsvcs/declare
```

---

## DO (Declarative Onboarding)

DO automates initial BIG-IP configuration.

### Example DO Declaration

```bash
curl -sk -u admin:password \
  -H "Content-Type: application/json" \
  -X POST https://bigiq.local/mgmt/shared/declarative-onboarding \
  -d '{
    "class": "DO",
    "declaration": {
      "schemaVersion": "1.0.0",
      "class": "Device",
      "Common": {
        "class": "Tenant",
        "hostname": "bigip01.local",
        "admin": {
          "class": "User",
          "userType": "regular",
          "password": "admin123",
          "shell": "bash"
        },
        "myDns": {
          "class": "DNS",
          "nameServers": ["8.8.8.8", "8.8.4.4"]
        },
        "myNtp": {
          "class": "NTP",
          "servers": ["pool.ntp.org"]
        },
        "myProvisioning": {
          "class": "Provision",
          "ltm": "nominal"
        },
        "internal": {
          "class": "VLAN",
          "tag": 100,
          "interfaces": [{"name": "1.1", "tagged": false}]
        },
        "internal-self": {
          "class": "SelfIp",
          "address": "192.168.1.1/24",
          "vlan": "internal"
        }
      }
    },
    "targetHost": "10.10.10.50"
  }'
```

---

## Analytics & Reporting

### View Application Statistics

```bash
# Application analytics
curl -sk -u admin:password \
  'https://bigiq.local/mgmt/cm/analytics/module/metrics?$filter=module%20eq%20%27adc%27'
```

### Generate Reports

1. **Navigate to**: Monitoring → DASHBOARDS & REPORTS
2. **Select**: Report type (Traffic, Security, etc.)
3. **Configure**: Time range and filters
4. **Export**: PDF or CSV

---

## Troubleshooting BIG-IQ

### Check Device Status

```bash
# Device group status
curl -sk -u admin:password \
  https://bigiq.local/mgmt/cm/device-resolver/device-groups

# Specific device health
curl -sk -u admin:password \
  https://bigiq.local/mgmt/cm/device-resolver/device-groups/cm-adccore-allbigipDevices/devices
```

### Check Task Status

```bash
# List recent tasks
curl -sk -u admin:password \
  'https://bigiq.local/mgmt/cm/global/tasks/device-discovery?$top=10&$orderby=lastUpdateMicros%20desc'
```

### Common Issues

| Issue | Cause | Resolution |
|-------|-------|------------|
| Discovery fails | Network/creds | Verify connectivity, credentials |
| Import conflicts | Existing config | Choose conflict resolution policy |
| Deploy fails | Validation error | Check BIG-IP logs |
| License assignment fails | Pool exhausted | Add more licenses |

### Logs

```bash
# BIG-IQ REST API logs
/var/log/restjavad.0.log

# Device discovery logs
/var/log/restjavad-cms.0.log

# System logs
/var/log/ltm
```

---

## Quick Reference

| Task | GUI Path | API Endpoint |
|------|----------|--------------|
| Add device | Devices → Add | `/mgmt/cm/global/tasks/device-discovery` |
| Import LTM | Devices → Import | `/mgmt/cm/global/tasks/device-import` |
| Deploy config | Deployment → Deploy | `/mgmt/cm/adc-core/tasks/deploy-configuration` |
| View virtuals | Configuration → Virtual | `/mgmt/cm/adc-core/working-config/ltm/virtual` |
| License assign | License → Assign | `/mgmt/cm/device/licensing/pool/...` |
| AS3 deploy | Applications → AS3 | `/mgmt/shared/appsvcs/declare` |

---

## Related Topics
- [[f5-bigip-commands]]
- [[f5-bigip-troubleshooting]]
- [[f5-bigip-irules]]
