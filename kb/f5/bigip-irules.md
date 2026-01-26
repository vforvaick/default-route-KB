---
title: F5 BIG-IP iRules Guide
vendor: f5
category: scripting
tags: [f5, big-ip, irules, tcl, scripting, traffic-management]
difficulty: advanced
time_to_resolve: varies
created_at: 2026-01-26
updated_at: 2026-01-26
last_verified: 2026-01-26
related:
  - "[[f5-bigip-commands]]"
  - "[[f5-bigip-troubleshooting]]"
---

# F5 BIG-IP iRules Guide

## Overview

iRules are TCL-based scripts that allow granular control over traffic processing on F5 BIG-IP.

---

## iRule Basics

### Structure
```tcl
when <EVENT> {
    # Code to execute
}
```

### Common Events

| Event | Trigger |
|-------|---------|
| CLIENT_ACCEPTED | TCP connection from client |
| HTTP_REQUEST | HTTP request received |
| HTTP_RESPONSE | HTTP response from server |
| HTTP_RESPONSE_DATA | Response body available |
| LB_SELECTED | Pool member selected |
| SERVER_CONNECTED | Connection to server established |

---

## Essential iRule Commands

### HTTP Commands
```tcl
# Get/Set HTTP elements
HTTP::host                    # Get Host header
HTTP::uri                     # Get URI
HTTP::path                    # Get path (without query)
HTTP::query                   # Get query string
HTTP::method                  # GET, POST, etc.
HTTP::header <name>           # Get specific header
HTTP::header insert <n> <v>   # Insert header
HTTP::header replace <n> <v>  # Replace header
HTTP::header remove <name>    # Remove header
HTTP::redirect <url>          # Redirect client
HTTP::respond <code> content <body>  # Custom response
```

### IP and Connection
```tcl
IP::client_addr               # Client IP address
IP::server_addr               # Server IP
IP::local_addr                # Virtual server IP
TCP::client_port              # Client port
TCP::local_port               # Virtual server port
```

### Pool and Selection
```tcl
pool <pool_name>              # Select pool
pool <pool_name> member <ip> <port>  # Select specific member
LB::server pool <pool> addr <ip> port <port>  # Change after selection
```

---

## Common iRule Examples

### URL Redirect
```tcl
when HTTP_REQUEST {
    # HTTP to HTTPS redirect
    if { [TCP::local_port] == 80 } {
        HTTP::redirect "https://[HTTP::host][HTTP::uri]"
    }
}
```

### Host-Based Routing
```tcl
when HTTP_REQUEST {
    switch -glob [string tolower [HTTP::host]] {
        "api.*" {
            pool pool_api
        }
        "www.*" -
        "*.example.com" {
            pool pool_web
        }
        default {
            pool pool_default
        }
    }
}
```

### Path-Based Routing
```tcl
when HTTP_REQUEST {
    switch -glob [HTTP::path] {
        "/api/*" {
            pool pool_api
        }
        "/static/*" {
            pool pool_cdn
        }
        "/admin/*" {
            # Restrict to internal IPs
            if { [class match [IP::client_addr] equals internal_networks] } {
                pool pool_admin
            } else {
                HTTP::respond 403 content "Access Denied"
            }
        }
        default {
            pool pool_web
        }
    }
}
```

### Add Custom Headers
```tcl
when HTTP_REQUEST {
    # Add client IP for backend
    HTTP::header insert "X-Forwarded-For" [IP::client_addr]
    HTTP::header insert "X-Real-IP" [IP::client_addr]
}

when HTTP_RESPONSE {
    # Add security headers
    HTTP::header insert "X-Frame-Options" "SAMEORIGIN"
    HTTP::header insert "X-Content-Type-Options" "nosniff"
    HTTP::header insert "Strict-Transport-Security" "max-age=31536000"
}
```

### Rate Limiting
```tcl
when CLIENT_ACCEPTED {
    set client_ip [IP::client_addr]
}

when HTTP_REQUEST {
    # Use table for rate tracking
    set request_count [table incr -subtable "rate_limit" $client_ip]
    
    if { $request_count == 1 } {
        # First request, set expiry
        table timeout -subtable "rate_limit" $client_ip 60
    }
    
    if { $request_count > 100 } {
        # Rate limit exceeded (100 req/min)
        log local0. "Rate limit exceeded: $client_ip"
        HTTP::respond 429 content "Too Many Requests"
    }
}
```

### Maintenance Mode
```tcl
when HTTP_REQUEST {
    if { [active_members pool_web] == 0 } {
        HTTP::respond 503 content {
            <html>
            <head><title>Maintenance</title></head>
            <body>
            <h1>Under Maintenance</h1>
            <p>We'll be back shortly.</p>
            </body>
            </html>
        } "Content-Type" "text/html"
    }
}
```

### URI Rewrite
```tcl
when HTTP_REQUEST {
    # Rewrite /old-path to /new-path
    if { [HTTP::path] starts_with "/old-path" } {
        set new_uri [string map {"/old-path" "/new-path"} [HTTP::uri]]
        HTTP::uri $new_uri
    }
}
```

### Load Balancing Based on Cookie
```tcl
when HTTP_REQUEST {
    if { [HTTP::cookie exists "AppVersion"] } {
        switch [HTTP::cookie "AppVersion"] {
            "v2" {
                pool pool_v2
            }
            "v1" {
                pool pool_v1
            }
        }
    }
}
```

### Log All Requests
```tcl
when HTTP_REQUEST {
    set log_string "Client=[IP::client_addr]"
    append log_string " Method=[HTTP::method]"
    append log_string " Host=[HTTP::host]"
    append log_string " URI=[HTTP::uri]"
    append log_string " Agent=[HTTP::header User-Agent]"
    log local0. $log_string
}

when HTTP_RESPONSE {
    log local0. "Response: [HTTP::status] for [IP::client_addr]"
}
```

---

## Data Groups (Classes)

### Using Data Groups
```tcl
# Check if IP is in data group
if { [class match [IP::client_addr] equals allowed_ips] } {
    # Allow access
}

# Get value from data group
set redirect_url [class match -value [HTTP::host] equals host_redirects]
if { $redirect_url ne "" } {
    HTTP::redirect $redirect_url
}
```

### Create Data Group via TMSH
```bash
# Create IP data group
tmsh create ltm data-group internal allowed_ips {
    type ip
    records add {
        10.0.0.0/8 { }
        192.168.0.0/16 { }
    }
}

# Create string data group
tmsh create ltm data-group internal host_redirects {
    type string
    records add {
        "old.example.com" { data "https://new.example.com" }
        "legacy.example.com" { data "https://www.example.com" }
    }
}
```

---

## Performance Best Practices

1. **Avoid excessive string operations**
   ```tcl
   # Bad: Multiple string operations
   set uri [HTTP::uri]
   set lower_uri [string tolower $uri]
   set trimmed [string trim $lower_uri]
   
   # Better: Combine operations
   set uri [string tolower [string trim [HTTP::uri]]]
   ```

2. **Use `switch` instead of multiple `if/else`**
   ```tcl
   # Better performance for multiple conditions
   switch -glob [HTTP::path] {
       "/api/*" { pool pool_api }
       "/web/*" { pool pool_web }
   }
   ```

3. **Early returns**
   ```tcl
   when HTTP_REQUEST {
       # Return early if no processing needed
       if { [HTTP::path] eq "/health" } { return }
       
       # Complex logic here
   }
   ```

4. **Use data groups for large lists**
   - Don't hardcode large lists in iRules
   - Data groups are optimized for lookups

---

## Deploy iRule

```bash
# Create iRule
tmsh create ltm rule irule_redirect {
when HTTP_REQUEST {
    HTTP::redirect "https://[HTTP::host][HTTP::uri]"
}
}

# Assign to virtual server
tmsh modify ltm virtual vs_http rules { irule_redirect }

# Remove from virtual server
tmsh modify ltm virtual vs_http rules none

# Delete iRule
tmsh delete ltm rule irule_redirect
```

---

## Related Topics
- [[f5-bigip-commands]]
- [[f5-bigip-troubleshooting]]
- [[f5-bigiq-management]]
