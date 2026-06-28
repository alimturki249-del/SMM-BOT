from database import get_setting, set_setting

def add_media_url(bot, msg):
    parts = msg.text.split(maxsplit=1)
    if len(parts) < 2:
        return bot.send_message(msg.chat.id,
            "Usage:\n/addmedia url1,url2,url3")
    
    existing = get_setting("media_urls") or ""
    new_urls = parts[1].strip()
    
    if existing:
        all_urls = existing + "," + new_urls
    else:
        all_urls = new_urls
    
    # Remove duplicates
    url_list = list(dict.fromkeys([u.strip() for u in all_urls.split(",") if u.strip()]))
    final = ",".join(url_list[:5])  # max 5
    
    set_setting("media_urls", final)
    count = len(url_list[:5])
    bot.send_message(msg.chat.id, f"✅ Total {count} media saved!\n\n" + "\n".join(f"{i+1}. {u}" for i,u in enumerate(url_list[:5])))
