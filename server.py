from pathlib import Path
import json
import re

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from bilibili_api import video

try:
    from bilibili_api import select_client, request_settings
    select_client("curl_cffi")
    request_settings.set("impersonate", "chrome131")
except Exception as e:
    print("curl_cffi 设置失败，将使用默认请求方式：", e)


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "bili_cloud_data.json"
INDEX_FILE = BASE_DIR / "index.html"

app = FastAPI(title="B站达标监控后端")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def index():
    if not INDEX_FILE.exists():
        raise HTTPException(status_code=404, detail="index.html 不存在")
    return FileResponse(INDEX_FILE)


@app.get("/api/cloud-data")
async def get_cloud_data():
    if not DATA_FILE.exists():
        return JSONResponse(
            {
                "version": "empty",
                "exportTime": None,
                "videos": [],
                "nextId": 1
            },
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )

    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"读取 bili_cloud_data.json 失败：{e}")

    return JSONResponse(
        data,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0"
        }
    )


@app.get("/api/bili-video")
async def get_bili_video(bvid: str):
    bvid = bvid.strip()

    if not re.match(r"^BV[0-9A-Za-z]{8,20}$", bvid):
        raise HTTPException(status_code=400, detail="BV号格式不正确")

    try:
        v = video.Video(bvid=bvid)
        info = await v.get_info()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"B站数据获取失败：{e}")

    stat = info.get("stat", {})

    return {
        "code": 0,
        "data": {
            "bvid": info.get("bvid", bvid),
            "title": info.get("title", "无标题"),
            "stat": {
                "like": stat.get("like", 0),
                "coin": stat.get("coin", 0),
                "favorite": stat.get("favorite", 0),
                "view": stat.get("view", 0),
                "danmaku": stat.get("danmaku", 0),
                "reply": stat.get("reply", 0),
                "share": stat.get("share", 0)
            },
            "url": f"https://www.bilibili.com/video/{bvid}"
        }
    }