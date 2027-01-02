# DownTownVilla V3 2027

Telegram media search and management bot. No streaming or web player.

## Run it
1. `cp .env.example .env` and fill in API_ID, API_HASH, BOT_TOKEN, ADMINS, LOG_CHANNEL and at least one SYSTEM, USER, MEDIA and BACKUP database.
2. `pip install -r requirements.txt`
3. `python main.py`

Docker: `docker build -t dtv3 . && docker run --env-file .env -p 8080:8080 dtv3`

Using your old V2 database: keep the same URIs, database names and SESSION. Back up first.

## More storage
Add `MEDIA_DATABASE_02`, `_03`, … (up to 999), numbered without gaps. When one passes `INDEXING_THRESHOLD_MB`, new files go to the next. Total space is the sum of the databases you add.

## Extra commands
`/features` lists them: id, info, ping, alive, system, stickerid, font, img, plan, myplan, redeem, gencode, refer, top_search, users, logs, restart, leave, invite, delete, deletefiles, movie_update, post.

## Add your own feature
Copy `docs/new_feature_template.py` into `plugins/features/`, edit it and restart. The kit in `core/feature.py` handles admin checks and errors.

## Not carried over from DreamXBotz
Streaming/web player, IMDb poster templates and fonts editor, the DreamBot settings UI (V3 has its own group panel), Telegram Stars/UPI payment screens.

## Credit
Extra features follow ideas from DreamXBotz Auto_Filter_Bot (AGPL-3.0).
