# Contributing

1. Create a branch named after the task. Never commit straight to `main`.
2. Run the app on your laptop. The [README](README.md#run-on-a-laptop) shows how.
3. Keep the change to one task, and add tests for new behaviour.
4. Run `make test`.
5. Add a line to the [changelog](CHANGELOG.md), and update the [learnings](docs/LEARNINGS.md) and [known limits](docs/KNOWN_LIMITS.md) if they changed.
6. Open a pull request and fill in the template.

Never commit keys, passwords, `.env` files or Terraform state. All project rules are in [AGENTS.md](AGENTS.md).

By contributing, you agree that your work is shared under the [MIT license](LICENSE).
