# Member 3 — Multi-Region Infrastructure & Disaster Recovery

## Objective

Maintain application availability during infrastructure and regional failures using an active-passive AWS architecture.

Read the root `AGENTS.md` before starting. All shared architecture, coding, Git, AWS and safety rules apply to this workstream.

## Responsibilities

| Area | Responsibilities |
| --- | --- |
| AI | Verify regional Bedrock model availability and configuration |
| Backend | Health checks, failure simulation and serving-region identification |
| Frontend | RegionStatus component and serving-region display |
| AWS | VPC, ECS Fargate, ECR, ALB, Route 53, CloudWatch and Amplify |
| DevOps | Terraform, Docker and regional deployments |
| Testing | Container failure, regional failover, failback, RTO and RPO |

## Folder ownership

```text
backend/app/
├── api/
│   ├── health.py
│   └── admin.py
└── availability/
    ├── health.py
    └── failure.py

frontend/src/components/RegionStatus/

infrastructure/terraform/
├── modules/
│   ├── networking/
│   ├── ecr/
│   ├── ecs/
│   ├── alb/
│   └── route53/
└── environments/
    ├── global/
    ├── us-east-1/
    └── us-west-2/

backend/tests/
└── test_availability.py

benchmarks/
└── failover.py
```

Shared ownership:

```text
backend/Dockerfile
docker-compose.yml
infrastructure/terraform/modules/cloudwatch/
```

## Architecture

| Region | Role |
| --- | --- |
| us-east-1 — Virginia | Primary |
| us-west-2 — Oregon | Secondary |

Each region contains:

- VPC, subnets and security groups.
- Application Load Balancer.
- ECS Fargate service with two application tasks.
- Regional ElastiCache instance.
- Access to regional Bedrock models.
- Local DynamoDB Global Table replica.
- CloudWatch logging.

Route 53 directs traffic to the primary region while it is healthy and switches to the secondary region when the primary becomes unhealthy.

## Implementation tasks

### Phase 1 — AWS prerequisites and contracts

- [ ] Verify AWS credentials and IAM permissions.
- [ ] Configure AWS budget alerts.
- [ ] Verify service quotas and regional service availability.
- [ ] Verify Bedrock model availability in both regions with Member 1.
- [ ] Verify domain ownership and Route 53 hosted zone configuration.
- [ ] Verify ACM certificate requirements for both regions.
- [ ] Agree on the regional failure switch schema with Member 2.
- [ ] Define the shared health and failure simulation API contracts.

### Phase 2 — Local implementation

- [ ] Configure the backend Dockerfile.
- [ ] Coordinate Docker Compose configuration with Members 1 and 2.
- [ ] Implement the liveness endpoint.
- [ ] Implement the regional health endpoint.
- [ ] Implement the regional failure simulation endpoint.
- [ ] Store failure state in shared regional storage.
- [ ] Implement middleware that returns 503 when regional failure is enabled.
- [ ] Include the serving region in chat responses.
- [ ] Configure structured application logging.

### Phase 3 — Virginia deployment

- [ ] Create the reusable networking Terraform module.
- [ ] Configure subnets and security groups.
- [ ] Configure outbound AWS service connectivity without NAT gateways.
- [ ] Create the ECR repository and push the backend image.
- [ ] Create the ECS Fargate module.
- [ ] Configure task execution and application IAM roles.
- [ ] Create the ALB module and HTTPS listener.
- [ ] Configure ALB target health checks using `/live`.
- [ ] Integrate Member 1's ElastiCache module.
- [ ] Integrate Member 2's DynamoDB module.
- [ ] Configure CloudWatch logs.
- [ ] Review Terraform plan and obtain approval before applying.
- [ ] Verify the application through the regional HTTPS endpoint.

### Phase 4 — Oregon deployment

- [ ] Reuse the same Terraform modules.
- [ ] Deploy the same application image and configuration.
- [ ] Configure regional Bedrock and ElastiCache access.
- [ ] Verify access to the Oregon DynamoDB replica.
- [ ] Coordinate cache reconstruction with Member 2.
- [ ] Verify the Oregon HTTPS endpoint independently.

### Phase 5 — Route 53 and failover

- [ ] Configure health checks against the individual regional endpoints.
- [ ] Configure primary and secondary failover DNS records.
- [ ] Configure the shared API domain.
- [ ] Verify normal traffic reaches Virginia.
- [ ] Enable Virginia's failure switch.
- [ ] Verify Route 53 detects the unhealthy primary.
- [ ] Verify traffic reaches Oregon.
- [ ] Disable Virginia's failure switch.
- [ ] Verify traffic eventually returns to Virginia.
- [ ] Record observed recovery and failback times.

### Phase 5 — Web page and Amplify

- [ ] Build the RegionStatus component using React and JavaScript.
- [ ] Display the region returned by the chat API.
- [ ] Connect the frontend repository to AWS Amplify through the console.
- [ ] Configure the public HTTPS API address.
- [ ] Configure backend CORS for the Amplify origin.
- [ ] Verify frontend functionality before and after failover.

Do not expose the admin key or AWS credentials in the frontend.

## API ownership

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/live` | Application process liveness for ALB |
| GET | `/health` | Regional availability for Route 53 |
| POST | `/admin/simulate-failure` | Enable or disable regional failure |

The failure simulation endpoint requires an admin key.

## Health check behavior

| Condition | /live | /health |
| --- | --- | --- |
| Application healthy | 200 | 200 |
| Regional failure switch enabled | 200 | 503 |
| Application process unavailable | Unreachable | Unreachable |

The failure switch must affect all ECS tasks in the selected region without affecting the other region.

When the failure switch is enabled, all endpoints except `/live` and the failure simulation endpoint must return 503.

Keep the ALB liveness check independent of the simulated regional failure so the application tasks remain available for testing and resetting the switch.

## Terraform rules

- Use reusable modules for regional resources.
- Maintain separate Terraform states for Virginia, Oregon and shared global resources.
- Use region variables instead of hardcoded region names.
- Do not provision duplicate global resources.
- Use the instance sizes specified in `AGENTS.md`, subject to verified service compatibility.
- Do not create NAT gateways.
- Restrict application inbound traffic to the ALB.
- Restrict Valkey inbound traffic to application tasks.
- Ensure ECS tasks have the outbound connectivity required for AWS services.
- Never commit Terraform state or credentials.
- Never run Terraform apply or destroy without approval.

## Dependencies

| Dependency | Provided by |
| --- | --- |
| Shared schemas and configuration | Everyone |
| Working backend container | Everyone |
| ElastiCache Terraform module | Member 1 |
| Bedrock IAM requirements | Member 1 |
| DynamoDB Global Tables module | Member 2 |
| Regional failure switch persistence | Member 2 |
| Oregon cache reconstruction | Member 2 |

Infrastructure modules can be developed before the backend implementation is complete. Use a minimal test container when necessary.

## Testing

- [ ] Both regional application endpoints respond successfully.
- [ ] ALB health checks pass.
- [ ] Stopping one ECS task does not make the service unavailable.
- [ ] Enabling the Virginia failure switch returns 503 from `/health`.
- [ ] Virginia's `/live` continues returning 200 during simulated failure.
- [ ] Oregon remains unaffected by Virginia's failure switch.
- [ ] Route 53 eventually routes requests to Oregon.
- [ ] The frontend displays Oregon as the serving region.
- [ ] Oregon returns previously cached answers after reconstruction.
- [ ] Disabling the failure switch allows traffic to return to Virginia.
- [ ] Admin endpoints reject unauthorized requests.

## Metrics to contribute (Phase 6)

| Metric | Measurement |
| --- | --- |
| Recovery time (RTO) | Time from simulated failure until successful service resumes through the shared API domain |
| Recovery point (RPO) | Observed data loss or missing records, evaluated with Member 2 |
| Application availability | Successful requests divided by total requests during testing |
| Failback time | Time from primary recovery until traffic returns |
| Infrastructure costs | Estimated AWS resource costs for the test period |
| Container recovery time | Time required for ECS to replace an unavailable task |

Record DNS caching effects separately from Route 53 health detection time. Do not assume a fixed failover duration or guarantee zero data loss.

## Definition of done

- The same application is deployed in Virginia and Oregon.
- Both regions have independently accessible HTTPS endpoints.
- Route 53 directs normal traffic to Virginia.
- Simulated Virginia failure causes traffic to switch to Oregon.
- Oregon continues serving requests.
- The Amplify frontend displays the serving region correctly.
- Failback is verified.
- Infrastructure and availability tests pass.
- Recovery measurements are contributed to `RESULTS.md`.
- AWS cleanup instructions are documented.

## Out of scope

- GitHub Actions and CI/CD pipelines.
- Kubernetes.
- Active-active traffic routing.
- Automatic cache synchronization.
- Cross-region Bedrock inference fallback.
- Infrastructure topology visualization.
- Failover timeline charts.