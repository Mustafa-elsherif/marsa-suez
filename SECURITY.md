# Security

Please report a vulnerability privately through **Security → Report a vulnerability** on GitHub, not in a public issue. You will get an answer within a week.

What the project does to stay safe:

- The program only reads public files over HTTPS from two hosts, `earth-search.aws.element84.com` and the archive's bucket. It takes no credentials and stores none.
- The page is static. It loads nothing from other hosts, sets no cookies, and a content security policy allows only its own files.
- Every dependency is pinned with hashes in `requirements.lock`, every GitHub Action by commit. CodeQL and pip-audit run on each push and every week.
- Workflows have read access only. The weekly update may write to this repository, and nothing else may.
