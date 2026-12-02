bind = "0.0.0.0:8000"
workers = 2
threads = 2
timeout = 30
max_requests = 1000
max_requests_jitter = 100
accesslog = None
errorlog = "-"
capture_output = False
worker_tmp_dir = "/tmp"
# Caddy is the only externally reachable peer; no app port is published.
forwarded_allow_ips = "*"
