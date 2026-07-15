# Telegram Bot — Railway Deploy Guide (Hinglish)

Ek Telegram bot jisme group/admin buttons hain, aur admin seedhe Telegram se
buttons **add / edit / remove** kar sakta hai.

## Files
- `telegram_bot.py` — main bot code
- `requirements.txt` — Python libraries
- `Procfile` — Railway ko batata hai bot kaise chalana hai (worker process)
- `runtime.txt` — Python version
- `.gitignore` — kaunsi files GitHub pe nahi jaani chahiye

---

## Step 1 — Bot token ready rakhein
`@BotFather` pe jaakar `/revoke` karein (kyunki purana token kahin share ho chuka
hai) aur naya token copy kar lein. Ye token humein Railway mein daalna hai.

## Step 2 — Code GitHub pe daalein
1. GitHub pe ek **naya repository** banayein (private rakhein to behtar).
2. In 5 files ko us repo mein upload/push karein:
   `telegram_bot.py`, `requirements.txt`, `Procfile`, `runtime.txt`, `.gitignore`
   - Website se: repo mein "Add file" -> "Upload files" -> sab drag karke commit.

## Step 3 — Railway pe deploy karein
1. https://railway.app pe GitHub se login karein.
2. **New Project** -> **Deploy from GitHub repo** -> apni repo choose karein.
3. Railway automatically build karega (requirements install ho jayenge).

## Step 4 — Environment Variables set karein (ZAROORI)
Railway project -> **Variables** tab mein ye add karein:

| Variable | Value |
|----------|-------|
| `BOT_TOKEN` | aapka BotFather wala naya token |
| `ADMINS` | `BBFx_Ai` (comma se aur admins: `BBFx_Ai,dusra_admin`) |

Save karte hi bot dobara deploy hoga.

## Step 5 — Process type check karein
Railway -> service -> **Settings**. Agar wo web service maan raha ho aur port
maang raha ho, to koi baat nahi — `Procfile` mein `worker:` diya hai, isliye
ye background process ki tarah chalega. Deploy logs mein
`Bot chal raha hai...` dikhe to bot live hai. 🎉

Ab Telegram pe apne bot ko `/start` bhejein.

---

## (Recommended) Buttons ko permanent banayein — Railway Volume
Railway ka filesystem har redeploy pe reset hota hai, isliye `buttons.json`
gayab ho sakti hai. Isse permanent karne ke liye:

1. Railway service -> **Variables** -> ek aur variable add karein:
   `DATA_DIR` = `/data`
2. Service -> **Settings** -> **Volumes** -> **Add Volume**:
   - Mount path: `/data`
3. Redeploy. Ab `/addbutton` se add kiye buttons hamesha save rahenge.

---

## Admin Commands (yaad ke liye)
- `/buttons` — saare buttons list (number ke saath)
- `/addbutton Naam | https://link` — naya button
- `/editbutton 2 | Naya Naam | https://newlink` — button #2 edit
- `/removebutton 2` — button #2 hataayein

Note: Admin check aapke Telegram **username** se hota hai — dhyaan rakhein ki
admin account ka username set ho.
