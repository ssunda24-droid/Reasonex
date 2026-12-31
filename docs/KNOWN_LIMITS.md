# Known limits

What Reasonex cannot do yet, or does imperfectly. Each entry says what happens and when to fix it. Remove an entry when it is fixed, and add the fix to the [changelog](../CHANGELOG.md).

## Cache

| Limit | What happens | When to fix it |
| --- | --- | --- |
| Some different questions still share an answer | "From S3 to EC2" can get the answer for "to S3 from EC2", and "When was the telephone invented?" can get the answer for "Who invented the telephone?". More in the [evaluation](EVALUATION.md#known-problems) | Before real users |
| The safety rules are a word list | Some private questions still get cached, such as "Where does John Smith live?". Do not enter real private data | Before real users |
| The safety rules are strict | Some harmless questions, such as "How old is the universe?", skip the cache and cost an AI call | If too many questions skip the cache |
| Safety rules exist only in English | Other languages always skip the cache | If we support another language |

## Data and rebuild

| Limit | What happens | When to fix it |
| --- | --- | --- |
| Answers are saved to DynamoDB after the reply | If the app crashes at that moment, a rebuild cannot restore that answer | Only if losing one is a real problem |
| `/v1/metrics` reads every request each time | It gets slower as requests add up | When we have more than a few thousand requests |
| "Most asked" can count too low | If someone first asks an approved question in other words, later copies can reuse that answer and are not counted | If the exact numbers matter |
| The rebuild lock lasts 5 minutes | If Valkey freezes during a rebuild, the next one can return 409 for up to 5 minutes | If rebuilds take longer than 5 minutes |
| Saved answers last one day | A rebuild restores nothing if nobody asked a new question in the last day | Raise `CACHE_TTL_SECONDS` if we need them longer |
| No live copying between the two caches | Oregon's cache is empty until someone runs a rebuild | Left out on purpose |

## Availability

| Limit | What happens | When to fix it |
| --- | --- | --- |
| A DynamoDB that never answers slows every request | Each request waits about 6 seconds while reading the failure switch | If DynamoDB is often slow |
| "Only one AI call" needs Valkey | If Valkey is down, identical questions each call the AI | Left out on purpose |
| The question limit also needs Valkey | If Valkey is down, each app copy counts by itself, so visitors can ask more | If we see misuse |
| Each region has one Valkey server | If it fails, the cache is empty until a new one is ready and rebuilt. Users still get answers from the AI | Before real users |

## AWS

| Limit | What happens | When to fix it |
| --- | --- | --- |
| Both regions share one certificate record | Destroying one region removes it for both. The other certificate still works, but cannot renew | Apply the remaining region again |
| `use1.` and `usw2.` have no failover | If that region is down, its address is down | On purpose. The shared `api.` address will fail over |
| DNS failover is not instant | Oregon took 2 min 36 s to take over in our one test | If visitors cannot wait that long |
| The page only tries the backup region after an error | If Virginia goes silent instead of returning an error, visitors wait up to 70 seconds and then see a message | If a silent failure happens |
| Merging does not update the Terraform web page | Visitors see the old page until someone applies `global` | If the page changes often |
| Terraform deploys the code on your laptop | Applying from an old branch puts old code on AWS | If more than one person deploys often |
| Old app images are never deleted | Each new version stays in both regions and costs a little storage | If there are many versions |
| `make destroy` needs one deploy first | Regions created before this change still refuse to delete image storage that holds images | Fixed by the next `make deploy` |
| A running region costs money all day | About $2.60 a day by our estimate, even with no visitors | Destroy it when nobody is testing |

## Not tested yet

- `make failover` on AWS. We did the first failover test by hand.
- A rebuild with many saved answers. On AWS we have only restored one.
- The response time test on AWS. We have only run it on a laptop.
- The web page switching to Oregon by itself on AWS.
- Uploading the app image with Terraform, and `make setup`, `make deploy` and `make destroy` on AWS. We tested them with fake AWS commands.
- Uploading the page with Terraform. The build and zip work, but there is no Amplify app to upload to yet.
- The new page and "Most asked" on AWS. We have only run them on a laptop.
- Many users at the same time.
