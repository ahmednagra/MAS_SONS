# Deployment — mas-sons.weberslink.org

Everything about where the M.A.S & SONS site runs, how it is deployed, and how it is kept apart from
StepNow, which shares the server. The code that does the work is `scripts/deploy.sh`,
`deploy/systemd/`, `deploy/nginx/` and `deploy/env/`; this page explains it.

**The one rule above all others: nothing done for MAS_SONS may affect StepNow.** See
[StepNow safety rules](#stepnow-safety-rules) before touching the server.

## At a glance

| | |
|---|---|
| Public address | https://mas-sons.weberslink.org — open to everyone, no password |
| Server | Hostinger VPS `srv1737236.hstgr.cloud`, IP `76.13.136.150`, KVM 1 (1 vCPU, 4 GB RAM, 2 GB swap, 50 GB disk), Ubuntu 24.04, France |
| Shared with | StepNow (`step-now.de`, `www.step-now.de`, `api.step-now.de`) — the live site on the same server |
| Domain DNS | weberslink.org, in a **separate** Hostinger account: A record `mas-sons` → `76.13.136.150` |
| Code on the server | `/srv/mas_sons` (a git checkout of `main`, reset on every deploy) |
| Runs as | Linux account `mas` — no login, no sudo, sandboxed by systemd |
| Backend | FastAPI, `127.0.0.1:8100`, service `mas-backend` |
| Frontend | Next.js, `127.0.0.1:3100`, service `mas-frontend` |
| Database | PostgreSQL 16 (shared server), own role and database `mas_sons` |
| Daily job | `mas-maintenance.timer` at 03:45: `scripts.migrate_db` creates next month's partitions |
| Web server | nginx (shared), own site file `/etc/nginx/sites-available/mas-sons.weberslink.org` |
| Certificate | Let's Encrypt, `/etc/letsencrypt/live/mas-sons.weberslink.org`, renewed automatically by certbot |
| Deploy settings | `/etc/mas-sons/deploy.env` (root only) |
| Deploy log | `/var/log/mas-sons-deploy.log` |
| Backups | None, by decision: the data is demo data that a deploy recreates |
| First deployed | 2026-12-19 |

The site is still a preview: demo stock, `noindex` and a `robots.txt` that blocks crawlers, email set to
log instead of send. See [Before launch](#before-launch).

## How MAS_SONS is kept apart from StepNow

| | StepNow | MAS_SONS |
|---|---|---|
| Code | `/root/stepnow` | `/srv/mas_sons` |
| Runs as | `root` | `mas` (unprivileged) |
| Services | `stepnow-backend`, `stepnow-frontend` | `mas-backend`, `mas-frontend`, `mas-maintenance` (+ timer) |
| Ports (loopback only) | 8000, 3000 | 8100, 3100 |
| Database | own role and database | `mas_sons` role and database — `deploy.sh` refuses `postgres` and `stepnow` |
| nginx site | `step-now.de` | `mas-sons.weberslink.org` |
| Certificate | `step-now.de` | `mas-sons.weberslink.org` |
| Memory limit | none | 700 MB per service (`MemoryMax`) |

What the `mas` account can do on the server:

| Path | Owner | `mas` can |
|---|---|---|
| `/srv/mas_sons` (code, venv, `node_modules`) | `root:mas` | read only |
| `Backend/.env`, `Frontend/.env.production.local` | `root:mas`, mode 640 | read only |
| `Backend/storage/`, `Backend/logs/`, `Frontend/.next/` | `mas` | read and write |
| `/root`, `/home` — StepNow's code and secrets | — | not even see |

The services also run with `ProtectSystem=strict`, `ProtectHome`, `NoNewPrivileges`, a private `/tmp`,
no capabilities and other users' processes hidden (`systemd-analyze security` rates both 2.9 "OK"). A
bug or break-in in MAS_SONS can't read StepNow's files, change its own code, or change the deploy
script that root runs.

**Still shared**, and so the places to be careful: the operating system, PostgreSQL, nginx, the one
CPU, memory and disk. Restarting any of them affects both sites.

## StepNow safety rules

For anything done on this server for MAS_SONS:

1. **Never touch StepNow's files, services, database or nginx site.** Nothing under `/root/stepnow`,
   no `stepnow-*` service, no StepNow database, no `/etc/nginx/sites-available/step-now.de`.
2. **Reload, never restart, shared services.** `systemctl reload nginx` keeps connections alive;
   restarting nginx or PostgreSQL, or rebooting, takes StepNow down and needs the owner's approval
   and a quiet time.
3. **Test nginx before reloading.** `nginx -t` first; a broken MAS site file would block StepNow's
   next reload too. `deploy.sh` restores the previous file if the test fails.
4. **Compare StepNow before and after.** Record its answers first, change, record again, and undo the
   change if anything differs. This is how every server change on 2026-12-19 was made:

   ```bash
   code() { curl -s -o /dev/null -w "%{http_code}" --max-time 15 "$1"; }
   snap() { echo "$(code https://step-now.de/) $(code https://www.step-now.de/) $(code http://step-now.de/) \
     $(code https://api.step-now.de/) $(code https://api.step-now.de/health) \
     $(echo | openssl s_client -connect 127.0.0.1:443 -servername step-now.de 2>/dev/null | openssl x509 -noout -subject)"; }
   BEFORE=$(snap)
   # … make the change, nginx -t, systemctl reload nginx, sleep 3 …
   [ "$BEFORE" = "$(snap)" ] || echo "StepNow changed — undo now"
   ```

   As of 2026-12-19 StepNow answers `200 200 301 404 404 subject=CN = step-now.de`. The two 404s are
   how `api.step-now.de` already answered `/` and `/health` before any MAS work; they are its normal
   state, not a fault.
5. **Mind memory during builds.** The Next.js build needs 1.5–2.5 GB for a few minutes. `deploy.sh`
   runs it at low priority with a capped heap, and the 2 GB swap absorbs the peak, but on the 4 GB
   plan StepNow can slow down while it runs. Deploy at a quiet time; upgrading to KVM 2 (8 GB)
   removes the risk.
6. **Ask first** before any change outside MAS_SONS's own files: firewall, SSH, packages, reboots.

## DNS (one-time, done)

weberslink.org's DNS is managed in a different Hostinger account from the one that holds the VPS
(hPanel → Domains → DNS → weberslink.org). One record links them:

| Type | Name | Points to | TTL |
|---|---|---|---|
| A | `mas-sons` | `76.13.136.150` | 14400 |

- Use a hyphen. Let's Encrypt refuses names with an underscore (`mas_sons`).
- Don't use hPanel's **Websites → Domains → Add subdomain**. That creates a site on weberslink.org's
  web hosting (`/public_html/…`), not a DNS record pointing at the VPS.
- Check it from anywhere: `dig +short mas-sons.weberslink.org` must print `76.13.136.150`.

## Deploying

The server always deploys what is on GitHub's `main`, so **commit and push first**. Then, as root on
the server, start from the latest script on GitHub (this also works on a brand-new server):

```bash
curl -fsSL https://raw.githubusercontent.com/ahmednagra/MAS_SONS/main/scripts/deploy.sh -o /root/mas-deploy.sh
nohup setsid bash /root/mas-deploy.sh > /root/mas-deploy.out 2>&1 < /dev/null &
tail -f /root/mas-deploy.out
```

`nohup setsid` keeps it running if the SSH connection drops. It takes about 3–5 minutes, most of it
the Next.js build. The site is down from step 4 until step 10; StepNow is not.

Why download it rather than run `/srv/mas_sons/scripts/deploy.sh`: that file is the version from the
*previous* deploy, and it only updates itself at step 5. If the new version changed steps 1–4, the
old one runs them. On 2026-12-19 that stopped a deploy at step 2 (harmlessly: nothing had been
stopped yet). Another branch: `MAS_BRANCH=feature-x bash /root/mas-deploy.sh`.

### What the script does

1. **Preflight** — installs missing packages (git, nginx, certbot, python3-venv, postgresql); checks
   Python ≥ 3.11 and Node ≥ 20.9; creates the `mas` account if missing and checks it can run both
   (Node or Python under `/root` would fail here, before anything stops); adds 2 GB swap if there is
   none; needs 2 GB free disk.
2. **Deploy settings** — creates `/etc/mas-sons/deploy.env` on the first run with a random admin
   password, printed once at the end.
3. **DNS + certificate** — checks the A record points at this server, then gets the certificate
   (first run only).
4. **Stop** `mas-frontend`, then `mas-backend`.
5. **Pull** — `git fetch` + `reset --hard origin/main`. Ignored files (`.env`, uploads, logs) are kept.
   An old checkout at `/root/mas_sons` is moved to `/srv/mas_sons` first.
6. **Env files** — creates `Backend/.env` (generated secrets) and `Frontend/.env.production.local`
   from `deploy/env/*.template` if missing, never overwrites them, checks required keys.
7. **Database** — creates the `mas_sons` role and database if missing, syncs the role's password
   with `Backend/.env`, gives it ownership of the database and schema, installs `citext`, and checks
   it can create tables.
8. **Backend** — venv and `pip install`, sets file ownership, then as `mas`: migrations
   (`python -m scripts.migrate_db`) and seeders (`python -m scripts.seed_db`: reference data, demo
   units and photos, demo admin). Both are safe to re-run.
9. **Start backend**, wait for `/health/ready`.
10. **Frontend** — `npm ci`, clean `next build` against the running backend, hand `.next` to `mas`,
    start, health check.
11. **nginx** — install the MAS site file, `nginx -t` (restores the previous file on failure), reload.
12. **Smoke test** — `/`, `/stock` and `robots.txt` on the public address (each retried 3 times), and
    a check that `https://step-now.de/` still answers 200.

Any failure stops the script and names the step. If it stopped after step 4, only MAS_SONS is down;
fix the cause and run it again — every step is safe to repeat.

### After a deploy

```bash
curl -sI https://mas-sons.weberslink.org/ | head -1          # HTTP/2 200
curl -sI https://step-now.de/ | head -1                      # HTTP/2 200 — StepNow untouched
systemctl is-active mas-backend mas-frontend stepnow-backend stepnow-frontend
echo | openssl s_client -connect mas-sons.weberslink.org:443 -servername mas-sons.weberslink.org 2>/dev/null \
  | openssl x509 -noout -subject -enddate                      # CN = mas-sons.weberslink.org
```

## Logins and secrets

No secret is in git or in this page. On the server:

| What | Where |
|---|---|
| Staff admin (`/login` → `/admin`) | `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` in `/etc/mas-sons/deploy.env`. Created once; later deploys never reset it |
| Database password, `SECRET_KEY`, job token | `/srv/mas_sons/Backend/.env`, generated on the first deploy |
| Certbot account | `/etc/letsencrypt` |

Read them with `ssh root@76.13.136.150 cat /etc/mas-sons/deploy.env`. SSH to the server is by key.

## Site settings now

| Setting | Now | Where |
|---|---|---|
| Password on the whole site | Off (removed 2026-12-19) | `deploy/nginx/mas-sons.weberslink.org.conf` |
| Search engines | Blocked: `X-Robots-Tag: noindex` and `robots.txt` `Disallow: /` | same file |
| Email | `EMAIL_PROVIDER=console` — written to the log, not sent | `Backend/.env` |
| Theme | Follows the device; visitors can pin light or dark with the header toggle | Frontend |
| Unit photos | Public at `/uploads/…`, stored in `Backend/storage/uploads` | backend |
| Uploads | Up to 25 MB per request | nginx `client_max_body_size` |

## Day to day

```bash
journalctl -u mas-backend -u mas-frontend -f        # live logs
systemctl restart mas-backend mas-frontend          # restart MAS only, no rebuild
systemctl list-timers mas-maintenance.timer         # next maintenance run
nano /etc/mas-sons/deploy.env                       # deploy settings, then deploy again
```

## Troubleshooting

| You see | Cause | Fix |
|---|---|---|
| Browser: "certificate is from step-now.de" or another site | The MAS site file isn't installed yet (mid-deploy), or the name has no site | Wait for the deploy to finish. Unknown names are refused by the catch-all below |
| Deploy stops at step 3 with "DNS: … resolves to …" | The A record is missing or wrong | Fix it in weberslink.org's DNS, wait a few minutes, deploy again |
| Deploy stops at step 1–4 with an error the latest script doesn't have | The server's old copy of `deploy.sh` ran | Start from the downloaded copy, as in [Deploying](#deploying) |
| Deploy stops at step 1, "account 'mas' cannot run node" | Node installed under `/root` (nvm) | Install Node system-wide (NodeSource) |
| Backend not healthy | Bad `Backend/.env`, database unreachable | `journalctl -u mas-backend -n 80` |
| A service fails right after a deploy with "Permission denied" | Something needs to write outside uploads, logs or `.next` | Check the path in the log; add it to `ReadWritePaths` in the unit only if it is really needed |
| StepNow slow during a deploy | The build is using the CPU and memory | Expected for a few minutes on the 4 GB plan; see safety rule 5 |

### Server-wide catch-all (installed by hand)

`/etc/nginx/sites-enabled/000-default-reject` answers any name with no site of its own (the bare
IP, a stray DNS record): the TLS handshake is refused and plain HTTP is closed, so nobody is ever
shown another site's certificate. Without it nginx serves the first site it loads, which showed
StepNow's certificate on `mas-sons.weberslink.org` during the first deploy. Added on 2026-12-19 with
StepNow's answers compared before and after. It is server-wide, so `deploy.sh` doesn't manage it.

## Not done yet

On the server, each needing the owner's approval (they touch StepNow too):

- **Hostinger firewall** allows all TCP from anywhere, including PostgreSQL 5432. PostgreSQL only
  listens on localhost so it isn't reachable today, but the rules should allow only 22, 80 and 443.
- **SSH** allows root password login; it should be key-only. `ufw` and `fail2ban` are off.
- **A security update and a reboot** are pending. A reboot takes both sites down for about a minute.
- **StepNow** runs as root with no memory limit, and its only backup is Hostinger's weekly copy of
  the whole server. A nightly StepNow database backup was proposed and postponed.
- **KVM 2** (8 GB, 2 vCPU, about 100 PKR a month more) would make builds safe for StepNow.

### Before launch

1. Real stock and photos; delete the demo data.
2. Real contacts (phone, LINE, WhatsApp, email) and email sending (`EMAIL_PROVIDER=smtp` and the SMTP
   settings in `Backend/.env`).
3. A Japanese speaker checks the Japanese pages; a 行政書士 checks the privacy notice and the dealer
   ledger; the owner reads the Terms page.
4. Remove `X-Robots-Tag` and the `robots.txt` block from the nginx site file.
5. Backups for the MAS database and uploads, once there is real data.
6. Ideally its own domain and email domain, rather than a weberslink.org subdomain.

## Removing MAS_SONS from the server

None of this touches StepNow:

```bash
systemctl disable --now mas-frontend mas-backend mas-maintenance.timer
rm -f /etc/systemd/system/mas-*.service /etc/systemd/system/mas-*.timer && systemctl daemon-reload
rm -f /etc/nginx/sites-enabled/mas-sons.weberslink.org /etc/nginx/sites-available/mas-sons.weberslink.org
nginx -t && systemctl reload nginx
runuser -u postgres -- psql -c 'DROP DATABASE mas_sons;' -c 'DROP ROLE mas_sons;'
certbot delete --cert-name mas-sons.weberslink.org
rm -rf /srv/mas_sons /etc/mas-sons && userdel mas
```

Then delete the `mas-sons` A record in weberslink.org's DNS.

## History

| Date | Change |
|---|---|
| 2026-12-18 | Server checked: StepNow only, nothing of MAS_SONS yet. Migrations rehearsed on a copy of PostgreSQL 16 |
| 2026-12-19 | Deploy setup moved to the `mas` account and `/srv/mas_sons` with systemd sandboxing |
| 2026-12-19 | Domain changed to `mas-sons.weberslink.org`; first deploy; catch-all nginx site added |
| 2026-12-19 | Site password removed; light/dark toggle released |
