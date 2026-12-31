# Third-party notices

Reasonex uses the work of others. Our [MIT license](LICENSE) covers only our own code. Each project below keeps its own license. The versions are the ones in our lock files on 2026-12-31.

## Included in this repository

| Font | Copyright | License |
| --- | --- | --- |
| [Young Serif](https://github.com/noirblancrouge/YoungSerif) | 2023 The Young Serif Project Authors | [SIL Open Font License 1.1](frontend/src/fonts/young-serif-LICENSE.txt) |
| [Instrument Sans](https://github.com/Instrument/instrument-sans) | 2022 The Instrument Sans Project Authors | [SIL Open Font License 1.1](frontend/src/fonts/instrument-sans-LICENSE.txt) |

## Web page

| Library | Version | License |
| --- | --- | --- |
| react, react-dom | 19.3.1 | MIT |
| scheduler | 0.28.0 | MIT |

Vite and its plugin build the page. They are MIT, and are not part of it.

## Backend

| Library | Version | License |
| --- | --- | --- |
| boto3, botocore | 1.45.8 | Apache-2.0 |
| fastapi | 0.168.4 | MIT |
| pydantic | 2.14.4 | MIT |
| pydantic-settings | 2.16.4 | MIT |
| uvicorn | 0.58.0 | BSD-3-Clause |
| valkey | 6.2.0 | MIT |

These bring in more libraries, all listed in [`uv.lock`](backend/uv.lock). Their licenses are MIT, BSD, Apache-2.0 or PSF-2.0. The tests also use pytest (MIT) and httpx2 (BSD-3-Clause).

## Tools and services

These are downloaded when you use them, and are not in this repository.

| Tool | License |
| --- | --- |
| Terraform | Business Source License 1.1 |
| Terraform AWS provider | MPL-2.0 |
| Valkey | BSD-3-Clause |
| Python | PSF-2.0 |
| DynamoDB Local | Amazon's own license |

AWS, Amazon Bedrock and the other product names belong to their owners. Reasonex is not connected to or approved by them.
