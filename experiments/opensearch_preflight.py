"""Read-only HTTPS cluster info, interactive input; no stored credentials or endpoint."""
import base64
import getpass
import json
import re
import ssl
from urllib.request import Request,build_opener,HTTPSHandler,HTTPRedirectHandler
from urllib.error import HTTPError,URLError

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def main():
    host=input("OpenSearch hostname (without https://): ").strip()
    if not re.fullmatch(r"[a-zA-Z0-9-]+\.ap-south-1\.es\.amazonaws\.com",host):
        raise SystemExit("Expected Mumbai AWS OpenSearch hostname only")
    user=input("Assigned sandbox username: ").strip()
    password=getpass.getpass("Rotated sandbox password: ")
    token=base64.b64encode((user+":"+password).encode()).decode()
    req=Request("https://"+host+"/",headers={"Authorization":"Basic "+token,"Accept":"application/json"},method="GET")
    opener=build_opener(NoRedirect(),HTTPSHandler(context=ssl.create_default_context()))
    try:
        with opener.open(req,timeout=15) as response:
            version=json.load(response).get("version",{})
            print(json.dumps({"http_status":response.status,"distribution":version.get("distribution"),"version":version.get("number")},indent=2))
    except HTTPError as e:raise SystemExit(f"HTTP {e.code}; check assigned permissions; no changes made")
    except (URLError,TimeoutError):raise SystemExit("Connection failed; check network and TLS; no changes made")
if __name__=="__main__":main()
