# AWS access checklist — instructor-provided environment

Ask for the assigned region, permitted login method (SSO, temporary lab credentials or console-only), Neptune cluster/Workbench or in-VPC EC2/SSM route, OpenSearch domain type and auth, team1 index namespace, S3 bucket and assigned prefix, Neptune bulk loader IAM role and S3 gateway endpoint, allowed instance sizes, budget and shutdown policy.

Check local AWS CLI installation: aws --version. On macOS, install via brew install awscli if needed. If assigned IAM Identity Center, run aws configure sso --profile playlist-bridge and aws sso login --profile playlist-bridge. Follow course instructions for temporary lab credentials instead if that is the provided method. Do not share credential material. Use the approved profile and region, not an assumed region.

Read-only checks locally:
    aws sts get-caller-identity
    aws neptune describe-db-clusters --query 'DBClusters[].{Status:Status,Engine:Engine,Version:EngineVersion,IAMAuth:IAMDatabaseAuthenticationEnabled}' --output table
    aws opensearch list-domain-names --query 'length(DomainNames)' --output text

Identity output contains account identifiers: inspect privately, do not paste it or push it. List permission may be denied in a scoped lab even when assigned resources work; ask instructor, not for broad administrator access. Report only success/error codes, resource types, approved region and whether the assigned workbench opens. Neptune's private endpoint normally requires an approved in-VPC route; successful CLI control-plane listing does not establish data-plane connectivity. Do not make endpoints public or open security groups. No creates, deletes, uploads or load jobs in this step.

Official references:
- https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html
- https://docs.aws.amazon.com/neptune/latest/userguide/bulk-load.html
- https://docs.aws.amazon.com/neptune/latest/userguide/bulk-load-tutorial-vpc.html
