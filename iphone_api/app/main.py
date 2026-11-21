from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from .schemas import (
    IphoneRequest,
    IphoneResponse,
    VisionConditionResponse,
    BatteryHealthVisionResponse,
    DeviceInfoVisionResponse,
)
from .model_service import predict_price
from .vision_service import (
    analyze_iphone_multi_condition,
    analyze_battery_health_screenshot,
    analyze_device_info_screenshot,
)
from .database import init_db, simpan_riwayat, ambil_riwayat, ambil_dataset_excel

app = FastAPI(title="iPhone 11-17 Price Prediction API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/v1/predict", response_model=IphoneResponse)
def predict(req: IphoneRequest):
    data_dict = req.model_dump()
    hasil = predict_price(data_dict)
    simpan_riwayat(data_dict, hasil)
    return IphoneResponse(**hasil)


@app.post("/api/v1/detect-condition", response_model=VisionConditionResponse)
async def detect_condition(files: List[UploadFile] = File(...)):
    if len(files) != 6:
        raise HTTPException(
            status_code=400,
            detail=f"Wajib mengunggah tepat 6 foto (depan, belakang, atas, bawah, kanan, kiri). Diterima: {len(files)} foto.",
        )

    images_data = []
    for f in files:
        content = await f.read()
        if not content:
            raise HTTPException(status_code=400, detail=f"File {f.filename} kosong.")
        images_data.append((content, f.content_type or "image/jpeg"))

    try:
        hasil = analyze_iphone_multi_condition(images_data)
        return VisionConditionResponse(**hasil)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal memproses gambar: {str(e)}")


@app.post("/api/v1/detect-battery-health", response_model=BatteryHealthVisionResponse)
async def detect_battery_health(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="File screenshot Battery Health kosong.")

    try:
        hasil = analyze_battery_health_screenshot(content, mime_type=file.content_type or "image/jpeg")
        return BatteryHealthVisionResponse(**hasil)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal memproses screenshot Battery Health: {str(e)}")


@app.post("/api/v1/detect-device-info", response_model=DeviceInfoVisionResponse)
async def detect_device_info(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="File screenshot Mengenai/Tipe HP kosong.")

    try:
        hasil = analyze_device_info_screenshot(content, mime_type=file.content_type or "image/jpeg")
        return DeviceInfoVisionResponse(**hasil)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal memproses screenshot Mengenai: {str(e)}")


@app.get("/api/v1/history")
def history():
    return {"data": ambil_riwayat()}


@app.get("/api/v1/dataset")
def dataset(model: Optional[str] = None):
    return {"data": ambil_dataset_excel(model=model, limit=15)}