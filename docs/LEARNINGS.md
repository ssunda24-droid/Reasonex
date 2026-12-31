# Learnings

What surprised us, and what we do differently now. Add an entry when something breaks, takes much longer than expected, or turns out to work differently than we thought. Newest first in each section.

## AWS and Terraform

### A load test uses up the daily question limit
We raised the question limit in Oregon, asked 570 questions and put the limit back to 200 a day. The count stayed, so Oregon refused every question until midnight UTC, about an hour later. The page does not switch regions for a 429.
**Now:** run such a test shortly before midnight UTC, and only in the backup region.

### Check for saved answers before testing a rebuild
We were about to test the rebuild in Oregon, but the table had no saved answers. They expire after one day, and the last one was from the day before.
**Now:** ask Virginia a new question first, then run the rebuild in Oregon.

### The first table copy can fail, then work
Our first try to copy the DynamoDB table stopped with "security token is invalid". AWS created its copying role during that same run, so the role was probably not ready yet. The second try worked and took 12 minutes.
**Now:** if this happens in a new AWS account, check the plan again and retry once.

### Start with zero app copies
The app image can only be uploaded after Terraform creates the image storage. If the app service starts with two copies straight away, there is no image yet and the copies fail.
**Now:** Terraform uploads the image itself, before it starts the copies.

### A long Terraform run can lose the AWS login
While destroying Oregon, Terraform stopped after 16 minutes with "failed to refresh cached credentials". The `aws login` session is renewed about every 15 minutes, and Terraform could not renew it. AWS was slow to release the certificate of a deleted load balancer, which made the run that long. Nothing was damaged.
**Now:** run `aws login`, then run the same command again. Terraform continues where it stopped.

### Amplify creates the page's DNS record by itself
AWS refused our record for `reasonex.barath.fyi`. Our domain is in the same AWS account, so Amplify had already created one with another type.
**Now:** Terraform uses the same type as Amplify and takes over that record.

### Do not open a new address before it exists
If someone opens an address too early, their internet provider can remember "does not exist" for up to 15 minutes. It then looks broken after the deployment.
**Now:** open a new address only after the deployment has finished.

### Terraform remembers every value it reads
If Terraform reads the admin key, the key is saved in the Terraform state.
**Now:** Terraform only builds the address of the key. ECS reads the key itself when an app copy starts.

### A wildcard certificate saves work
One certificate for `*.reasonex.barath.fyi` covers `api.`, `use1.` and `usw2.`. Each region still needs its own, because a load balancer can only use a certificate from its own region.

### Merge first, then deploy shared things
Both regions depend on the `global` folder. Running `terraform apply` there from an older branch can undo newer changes.
**Now:** merge to `main` first, and only apply from the latest `main`.

## Cache and AI

### Similar words do not mean the same question
"Copy a file from S3 to EC2" and "from EC2 to S3" score about 0.98 out of 1, but need different answers. "What is RAG?" and "Can you explain RAG?" score only 0.91. No similarity limit can block the first pair and allow the second, so extra checks are needed.

## Backend

### An extra check must not break what still works
The failure switch is read from DynamoDB before each request. At first, a DynamoDB problem also blocked answers that were already in the cache.
**Now:** if the switch cannot be read, we treat it as off. It also has its own threads, so slow questions cannot hold up `/health`.

### Reply first, save after
When DynamoDB did not answer, users waited up to 12 seconds for an answer we already had.
**Now:** the answer goes to the user first, and is saved in DynamoDB after that. The trade-off is in [Known limits](KNOWN_LIMITS.md).

### Waiting requests should fail together
When the AI failed, ten identical questions tried it one after another, and the last user waited 10 seconds.
**Now:** if the first one fails, all of them get the error at once.

## Teamwork

### Git can merge without a conflict and still break the code
Two branches merged cleanly, but the lock file could not be read and `docker-compose.yml` had two `services:` sections.
**Now:** merge the latest `main` into the branch and run the tests before opening a pull request.

### Check where a pull request points before merging
A pull request was built on another one, so it pointed at that branch. It was merged before we changed it to `main`, and its code never reached `main`.
**Now:** look at the "into" branch at the top of the pull request. It must say `main`.
