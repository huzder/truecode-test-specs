# Merge policy

The `main` branch must be protected in GitHub with these settings:

- require a pull request before merging;
- require at least one approving review;
- dismiss stale approvals on new commits;
- require status check `update-and-generate`;
- allow auto-merge;
- do not allow force pushes or deletion;
- grant bypass only to the CI bot used by `CI_PR_TOKEN`.

The generated acceptance PR is dependent on the source PR. A human merges the
generated PR first; its `closed` event enables auto-merge for the source PR.
The workflow only creates the dependent PR for same-repository branches.

Repository setup:

1. Create a bot/PAT secret named `CI_PR_TOKEN` with contents and pull-request
   write access. A normal `GITHUB_TOKEN` will not trigger the second workflow.
2. Add repository variable `DOCUMENT_TO_SPECS_COMMAND` using
   `.github/document-to-specs.env.example` as the shape of the command.
3. Configure branch protection as above, then enable “Allow auto-merge”.
