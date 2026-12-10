import subprocess
from unittest.mock import patch
from mlops.aws_preflight import probe

def test_sanitized_read_only_success():
    with patch("mlops.aws_preflight.subprocess.run",return_value=subprocess.CompletedProcess([],0,"PRIVATE-ID","")) as p:
        assert probe("default","ap-south-1",["sts","get-caller-identity"])=="read_ok"
        command=p.call_args.args[0]
        assert command[-2:]==["sts","get-caller-identity"]
        assert "--profile" in command and "--region" in command

def test_error_categorization():
    with patch("mlops.aws_preflight.subprocess.run",return_value=subprocess.CompletedProcess([],254,"","AccessDenied: private ARN")):
        assert probe("default","ap-south-1",["sagemaker","list-pipelines"])=="permission_denied"

def test_missing_cli():
    with patch("mlops.aws_preflight.subprocess.run",side_effect=FileNotFoundError):
        assert probe("default","ap-south-1",["sts","get-caller-identity"])=="cli_missing"
