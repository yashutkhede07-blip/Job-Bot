"""Quick API verification script."""
import urllib.request, json, time

def call(url, method='GET'):
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {'error': e.code, 'reason': e.reason}
    except Exception as e:
        return {'error': str(e)}

time.sleep(2)

print('1. Initial Stats:')
print(json.dumps(call('http://127.0.0.1:8000/api/stats'), indent=2))

print('\n2. Import Default jobs.csv:')
print(json.dumps(call('http://127.0.0.1:8000/api/jobs/import', 'POST'), indent=2))

print('\n3. Stats after import:')
print(json.dumps(call('http://127.0.0.1:8000/api/stats'), indent=2))

print('\n4. Query jobs (Java Developer + Contract, 24h):')
req = urllib.request.Request('http://127.0.0.1:8000/api/jobs?title=Java+Developer&emp_type=Contract&hours=24')
with urllib.request.urlopen(req) as r:
    jobs = json.loads(r.read().decode())
companies = [j['company'] for j in jobs]
print(f'   Matched {len(jobs)} job(s): {companies}')

print('\n5. Trigger dry-run application (all Java Contract roles, last 168h):')
print(json.dumps(call('http://127.0.0.1:8000/api/apply/run?title=Java+Developer&emp_type=Contract&hours=168&dry_run=true', 'POST'), indent=2))
time.sleep(2)

print('\n6. Final Stats after dry-run:')
print(json.dumps(call('http://127.0.0.1:8000/api/stats'), indent=2))

print('\n7. Application Dispatch Log:')
logs = call('http://127.0.0.1:8000/api/applications')
for log in logs:
    status = log['status']
    email  = log['recruiter_email']
    title  = log['job_title']
    co     = log['company']
    print(f'   [{status}] {email} -> {title} @ {co}')
