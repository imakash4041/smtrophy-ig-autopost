"""Read-only: what can the Meta token in IG_ACCESS_TOKEN do on Facebook? Prints no token."""
import post as P

uid, tok = P.load_env()


def get(path, **params):
    try:
        return P.call("GET", f"{P.GRAPH}/{path}", tok, params)
    except P.IGError as e:
        return {"error": str(e)}


me = get("me", fields="id,name")
print("token belongs to:", me)
perms = get("me/permissions")
if "data" in perms:
    print("granted:", sorted(p["permission"] for p in perms["data"] if p["status"] == "granted"))
else:
    print("permissions:", perms.get("error"), "(a Page token has no /permissions; that is fine)")
acc = get("me/accounts", fields="id,name,tasks,instagram_business_account")
for pg in acc.get("data", []):
    print("page:", pg["id"], pg["name"], "tasks:", pg.get("tasks"),
          "linked IG:", (pg.get("instagram_business_account") or {}).get("id"),
          "<- this IG account" if (pg.get("instagram_business_account") or {}).get("id") == uid else "")
if "error" in acc:
    print("accounts:", acc["error"])
pg = get(me.get("id", "me"), fields="instagram_business_account")
print("if the token is a Page token, its linked IG:", pg)
try:
    import fb
    pid, ptok = fb.page_token(tok)
    info = P.call("GET", f"{P.GRAPH}/{pid}", ptok, {"fields": "id,name,followers_count"})
    print("page token OK:", info)
except Exception as e:
    print("page token FAILED:", e)
