# T16b — Mumbai cloud preflight (read-only)
 
Prior snapshot: 175,722 vertices and 2,868,316 edges; 293 MB source CSV. Not an estimate of Neptune indexed storage or RAM. Proposed single db.t4g.medium Standard writer for development, no replica, no automatic scale-up. Assess load errors before any resize. No AWS resources created here.

Use the previously approved default CLI profile and ap-south-1 region only; inspect STS locally and do not share identifiers. Existing buckets and resources are out of scope. A dedicated project VPC/subnets or an explicitly approved isolated configuration, private Neptune endpoint, IAM authentication, scoped loader role, same-region private S3 bucket and gateway endpoint, and in-VPC client are required. Do not change a shared route table or security group without separate approval. Use minimal permitted client access, no public Neptune port. No secrets.

## Cost and authorization
Indicative Mumbai Standard db.t4g.medium on-demand instance rate $0.1348/hour (third-party public price listing, verify AWS pricing/console before creating). 8 hours ~$1.08, 24 hours ~$3.24, 72 hours ~$9.71 instance-only. Storage, I/O, CPU credits, EC2, network, backup and taxes may add cost; educational credit applicability/expiry must be checked. AWS Budget is an alert, not a hard cap. Stop cluster between sessions; automatic restart after 7 days. Delete dedicated resources when no longer needed, after explicit review of retention/cleanup. No resources created until cost and source-data permission confirmed.

## References
- https://aws.amazon.com/neptune/pricing/
- https://instances.usage.ai/aws/neptune/region/ap-south-1
- https://docs.aws.amazon.com/neptune/latest/userguide/bulk-load.html
- https://docs.aws.amazon.com/neptune/latest/userguide/bulk-load-tutorial-vpc.html
- https://docs.aws.amazon.com/neptune/latest/userguide/manage-console-stop-start.html
- https://brianmcfee.net/data/aotm2011.html
- https://millionsongdataset.com/
Research release pages do not alone establish unrestricted cloud redistribution rights. Keep graph private and obtain/verify applicable academic-use permission. If unresolved, use synthetic fixture for cloud validation, retain full graph locally.

## Observed preflight (Dec 9)
Default subnets in ap-south-1a/b/c with 4091 available IPs each; no S3 endpoint or Neptune cluster returned. Read-only success only. Prefer dedicated project VPC and two private database subnets; no NAT gateway. Synthetic smoke-test fixture before real source-derived uploads. Request explicit approval for a first-session estimated credit target of $10 (not a cap) and confirm billing coverage before creation. AWS docs: https://docs.aws.amazon.com/neptune/latest/userguide/limits.html ; https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html ; https://docs.aws.amazon.com/neptune/latest/userguide/instance-types.html .
