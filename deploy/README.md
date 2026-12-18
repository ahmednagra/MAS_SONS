# deploy/

Server files for https://mas-sons.weberslink.org: systemd units, the nginx site file and the env
templates that `scripts/deploy.sh` installs.

Everything about the deployment — the server, DNS, how to deploy, logins, troubleshooting and the
rules that keep StepNow (same server) unaffected — is in [docs/deployment.md](../docs/deployment.md).

```bash
# on the server, as root, after pushing to main — always the latest script from GitHub
curl -fsSL https://raw.githubusercontent.com/ahmednagra/MAS_SONS/main/scripts/deploy.sh -o /root/mas-deploy.sh
bash /root/mas-deploy.sh
```
