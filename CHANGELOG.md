# Changelog

What changed in Reasonex, newest first. Add one line for each pull request, under the day you write it. Deployments get a line too.

## 2027-01-01

- `make destroy` now says what each part deletes, what stops working and what stays in AWS.

## 2026-12-31

- Deployed the web page with the new icon. The API did not change.
- **Version 1.0.0.** Added the MIT license, third-party notices, and the security and contributing guides.
- Wrote [ARCHITECTURE.md](docs/ARCHITECTURE.md): request flow, data, network, failure cases and decisions.
- Rewrote the README with results, diagrams and screenshots. Added an app icon, which the web page shows after the next deploy.
- Measured real questions on AWS: Oregon answered about 90 saved questions per second. Raised its question limit for the test and put it back. Added `benchmarks/question_load.py`. ([Results](RESULTS.md#real-questions))
- Measured a failover as a visitor: none of 30 questions failed, and an answer took 324 ms instead of 194 ms (middle values). Also measured many requests at once on AWS. Added `benchmarks/visitor.py` and `benchmarks/load.py`. ([Results](RESULTS.md#what-a-visitor-notices))
- **Finished Phase 6.** Rebuilt Oregon's cache on AWS: 19 answers in 105 ms. All results are in [RESULTS.md](RESULTS.md).
- Measured the response time on AWS: a miss took 1,382 ms, a similar hit 191 ms and an exact hit 66 ms (middle values). Also recorded the hit rate and the cost saved. ([Results](RESULTS.md#on-aws))
- Ran `make failover` on AWS. The web page switched to Oregon by itself, more than 2 minutes before the shared address moved. ([Results](RESULTS.md#with-the-page-switching-by-itself))
- Gave the web page its own address, `reasonex.barath.fyi`, which stays the same after a rebuild. It works in both regions.
- Deleted the hand-made Amplify app. The Terraform one is now the only web page, so merging to `main` no longer updates the page. `make deploy` does.
- **Rebuilt everything from zero with Terraform.** We destroyed both regions and the database, then built them again in 16 minutes. The new web page, "Most asked" and both regions work. ([Results](RESULTS.md#rebuild-from-zero))

## 2026-12-30

- Added `make failover`, which breaks Virginia, times the switch to Oregon and always repairs Virginia. Not run on AWS yet.
- **Finished Phase 5.** With Virginia's failure switch on, the web page showed answers from Oregon after 2 min 36 s. ([Results](RESULTS.md#failover))
- Terraform now builds and uploads the app image. Added a `Makefile`, so `make deploy` deploys everything in the right order and `make destroy` deletes it. Not applied yet.
- Gave the web page a new look: its colour shows a hit, a miss or not cached, and a bar shows which region answered.
- The page now lists the most asked questions, counted from the saved metrics. Only questions from our approved list can appear.
- The web page now asks Oregon straight away when Virginia fails, instead of waiting for the shared address to move.
- Added the Amplify app to Terraform. Applying it also uploads the web page and lets it call the API. Not applied yet.
- Put the web page on Amplify at `https://reasonex.amplify.app`, and allowed it to call the API in both regions.
- **Finished Phase 4.** After a rebuild, Oregon answered "What is RAG?" from the answer saved in Virginia.
- Added a response time test. On a laptop, a miss took 1,425 ms, a similar hit 189 ms and an exact hit 12 ms (middle values).
- Stopped the cache from sharing answers between most swapped or opposite questions, raised the similarity limit to 0.85, and added an accuracy test. ([#28](https://github.com/ssunda24-droid/Reasonex/pull/28))

## 2026-12-29

- **Deployed Oregon.** Two app copies run at `https://usw2.reasonex.barath.fyi`.

## 2026-12-28

- **Copied the DynamoDB table to Oregon.** An answer saved in Virginia reached Oregon in about 1 second (one test).
- Added a region status section showing which AWS region answered the last question and whether it is primary or secondary.
- Added Route 53 health checks and automatic DNS failover between Virginia and Oregon.
- **Deployed Virginia.** Two app copies run at `https://use1.reasonex.barath.fyi`. Phase 3 is done: "What is RAG?" was a miss, and "Can you explain RAG?" was a cache hit.
- Added the `usw2.reasonex.barath.fyi` address for Oregon, this changelog, the learnings and the known limits. ([#31](https://github.com/ssunda24-droid/Reasonex/pull/31))
- Added the setup that copies the DynamoDB table to Oregon. ([#30](https://github.com/ssunda24-droid/Reasonex/pull/30))
- Added the `use1.reasonex.barath.fyi` address for Virginia. ([#29](https://github.com/ssunda24-droid/Reasonex/pull/29))
- Added HTTPS certificates, and the location of the admin key. ([#27](https://github.com/ssunda24-droid/Reasonex/pull/27))
- Added the app service (ECS), load balancer and logs. ([#24](https://github.com/ssunda24-droid/Reasonex/pull/24))
- Added the Valkey cache and the permission to use Bedrock. ([#26](https://github.com/ssunda24-droid/Reasonex/pull/26))

## 2026-12-27

- Added `/health` and the failure switch for each region. ([#25](https://github.com/ssunda24-droid/Reasonex/pull/25))
- Moved the Terraform state to a shared, locked S3 bucket. ([#23](https://github.com/ssunda24-droid/Reasonex/pull/23))
- Added the backend Dockerfile. ([#22](https://github.com/ssunda24-droid/Reasonex/pull/22))

## 2026-12-26

- Added the DynamoDB table and the app's permission to use it. ([#20](https://github.com/ssunda24-droid/Reasonex/pull/20))
- Added the cache totals to the web page. ([#19](https://github.com/ssunda24-droid/Reasonex/pull/19))
- Added image storage (ECR) in both regions. ([#21](https://github.com/ssunda24-droid/Reasonex/pull/21))
- Added the network in both regions. ([#18](https://github.com/ssunda24-droid/Reasonex/pull/18))
- Fixed the crash message and stray stars in answers. ([#17](https://github.com/ssunda24-droid/Reasonex/pull/17))
- Added a limit on how many questions one visitor can ask. ([#16](https://github.com/ssunda24-droid/Reasonex/pull/16))
- Added the web page with the question box. ([#15](https://github.com/ssunda24-droid/Reasonex/pull/15))
- Stopped users waiting on slow saves and failed AI calls. ([#14](https://github.com/ssunda24-droid/Reasonex/pull/14))
- Added the chat endpoint, which joins the cache and the AI. ([#13](https://github.com/ssunda24-droid/Reasonex/pull/13))
- Added the cache rebuild endpoint, protected by an admin key. ([#12](https://github.com/ssunda24-droid/Reasonex/pull/12))

## 2026-12-25

- Connected the AI and embedding models on Bedrock. ([#11](https://github.com/ssunda24-droid/Reasonex/pull/11))
- Added the Valkey lock, so identical questions make only one AI call. ([#10](https://github.com/ssunda24-droid/Reasonex/pull/10))
- Closed gaps in the cache safety rules, and fixed error responses. ([#9](https://github.com/ssunda24-droid/Reasonex/pull/9))
- Added the Valkey cache store. ([#8](https://github.com/ssunda24-droid/Reasonex/pull/8))
- Fixed a broken `main`, and added the rebuild logic and `GET /v1/metrics`. ([#7](https://github.com/ssunda24-droid/Reasonex/pull/7))
- Brought the new app settings and the DynamoDB storage together. ([#6](https://github.com/ssunda24-droid/Reasonex/pull/6))
- Added DynamoDB storage for answers, metrics and the failure switch. ([#5](https://github.com/ssunda24-droid/Reasonex/pull/5))
- Added the rules for which questions are safe to cache. ([#4](https://github.com/ssunda24-droid/Reasonex/pull/4))
- Added the shared contracts. ([#2](https://github.com/ssunda24-droid/Reasonex/pull/2), [#3](https://github.com/ssunda24-droid/Reasonex/pull/3))

## 2026-12-24

- Added the empty project structure. ([#1](https://github.com/ssunda24-droid/Reasonex/pull/1))
