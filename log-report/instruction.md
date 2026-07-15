There is an Apache-style access log at `/app/access.log`. Parse it and write a
JSON summary report to `/app/report.json` with exactly these fields:

- `total_requests`: the total number of request lines in the log.
- `unique_ips`: the number of distinct client IP addresses that made requests.
- `top_path`: the single request path (e.g. `/index.html`) that appears most
  often across all requests.

Success criteria (all must hold):

1. `/app/report.json` exists and contains a valid JSON object.
2. `total_requests` equals the number of request lines in `/app/access.log`.
3. `unique_ips` equals the number of distinct client IPs in `/app/access.log`.
4. `top_path` equals the most frequently requested path in `/app/access.log`.
