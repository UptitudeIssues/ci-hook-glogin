import sys, json, urllib.request, urllib.error, time
tok = sys.argv[1]
aud = "//iam.googleapis.com/projects/163370784874/locations/global/workloadIdentityPools/freename-pool/providers/github-actions"
body = {"audience": aud, "grantType": "urn:ietf:params:oauth:grant-type:token-exchange",
 "requestedTokenType": "urn:ietf:params:oauth:token-type:access_token",
 "scope": "https://www.googleapis.com/auth/cloud-platform",
 "subjectTokenType": "urn:ietf:params:oauth:token-type:jwt", "subjectToken": tok}
req = urllib.request.Request("https://sts.googleapis.com/v1/token", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
ft = json.loads(urllib.request.urlopen(req, timeout=60).read())["access_token"]
u = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/github-actions@geometric-orbit-387800.iam.gserviceaccount.com:generateAccessToken"
rq = urllib.request.Request(u, data=json.dumps({"scope": ["https://www.googleapis.com/auth/cloud-platform"], "lifetime": "3600s"}).encode(), headers={"Authorization": "Bearer " + ft, "Content-Type": "application/json"})
at = json.loads(urllib.request.urlopen(rq, timeout=60).read())["accessToken"]
def call(method, url, data=None, auth=True, timeout=120):
    h = {"Content-Type": "application/json"}
    if auth: h["Authorization"] = "Bearer " + at
    rq = urllib.request.Request(url, method=method, data=json.dumps(data).encode() if data is not None else None, headers=h)
    try:
        rr = urllib.request.urlopen(rq, timeout=timeout); return rr.status, rr.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
base = "https://run.googleapis.com/v2/projects/geometric-orbit-387800/locations/europe-west1/services"
sid = "freename-glogin"
st, b = call("GET", base + "/" + sid)
print("get", sid, st, flush=True)
if st != 200:
    tmpl = {
        "serviceAccount": "163370784874-compute@developer.gserviceaccount.com",
        "containers": [{"image": "ghcr.io/browserless/chromium:latest",
                        "ports": [{"containerPort": 3000}],
                        "env": [{"name": "TOKEN", "value": "f8p2c9xq7m"}, {"name": "PORT", "value": "3000"},
                                {"name": "CONCURRENT", "value": "2"}, {"name": "CONNECTION_TIMEOUT", "value": "600000"}],
                        "resources": {"limits": {"cpu": "2000m", "memory": "2Gi"}}}],
        "vpcAccess": {"connector": "projects/geometric-orbit-387800/locations/europe-west1/connectors/default-connector", "egress": "ALL_TRAFFIC"},
        "scaling": {"maxInstanceCount": 1},
        "timeout": "600s"
    }
    st, b = call("POST", base + "?serviceId=" + sid, {"template": tmpl})
    print("create", st, b[:500].decode(errors="replace"), flush=True)
url = None
for i in range(40):
    st, b = call("GET", base + "/" + sid)
    try: j = json.loads(b)
    except Exception: j = {}
    if j.get("uri"): url = j["uri"]
    c = [x for x in j.get("conditions", []) if x.get("type") == "Ready"]
    if url and c and c[0].get("state") == "CONDITION_SUCCEEDED": break
    if c and c[0].get("state") == "CONDITION_FAILED":
        print("FAILED", json.dumps(c[0])[:600], flush=True); break
    time.sleep(6)
print("url", url, flush=True)
if url:
    pol = {"policy": {"bindings": [{"role": "roles/run.invoker", "members": ["allUsers"]}]}}
    stp, bp = call("POST", base + "/" + sid + ":setIamPolicy", pol)
    print("setIamPolicy", stp, bp[:200], flush=True)
    for path in ["/json/version", "/json/version?token=f8p2c9xq7m", "/", "/json/version"]:
        for attempt in range(8):
            st, b = call("GET", url + path + ("&" if "?" in path else "?") + "token=f8p2c9xq7m", auth=False, timeout=60)
            print("warm", path, attempt, st, b[:200], flush=True)
            if st == 200: break
            time.sleep(6)
open("meta.json", "w").write(json.dumps({"url": url, "sid": sid}, indent=1))
print("META", url)
