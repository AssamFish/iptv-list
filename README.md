# iptv-list

OwnTV 用的直播列表和节目表，每 6 小时自动更新一次。

| 用途 | 网址 |
|---|---|
| 频道列表 (M3U) | `https://raw.githubusercontent.com/AssamFish/iptv-list/live/hotel-tv.m3u` |
| 节目表 (EPG) | `https://raw.githubusercontent.com/AssamFish/iptv-list/live/epg.xml.gz` |

- 增删频道：改 `channels.m3u`，推送后会自动重新生成。
- `update.py` 会从来源更新已经改变的地址，并把 6 份节目表缩成一份，只留列表里的频道。
- `live` 分支由程序生成，不要手动修改。

本仓库不存放影片，只有第三方直播的链接。各频道的版权属于原电视台；公开或商业播放前，要先取得授权。

来源：iptv-org/iptv、vbskycn/iptv、BuddyChewChew/app-m3u-generator。节目表：AqFad2811/epg、fanmingming/live、matthuisman/i.mjh.nz。
