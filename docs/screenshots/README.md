# Screenshots

PNGs referenced from the root [`README.md`](../README.md).

| File | Screen |
|------|--------|
| `01-login.png` | Log in |
| `02-signup.png` | Sign up |
| `03-forgot-password.png` | Forgot password |
| `04-my-list.png` | My List |
| `05-item-detail.png` | Item detail |
| `06-overview.png` | Overview |
| `07-admin.png` | Admin household |

## Regenerating app screens (fixtures)

Auth shots (`01`–`03`) come from a live instance (local or NAS).

`04`–`07` are taken from HTML fixtures that reuse `frontend/src` CSS:

```bash
# from repo root
python3 -m http.server 8765
# open http://127.0.0.1:8765/docs/screenshot-fixtures/my-list.html
# (also item-detail.html, overview.html, admin.html)
# capture full-page screenshots into this folder
```
