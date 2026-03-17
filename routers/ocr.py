# -*- coding: utf-8 -*-

import os
import tempfile

import numpy as np
from fastapi import APIRouter, HTTPException, UploadFile, status
from models.OCRModel import *
from models.RestfulModel import *
from paddleocr import PaddleOCR
from utils.ImageHelper import base64_to_ndarray, bytes_to_ndarray

OCR_LANGUAGE = os.environ.get("OCR_LANGUAGE", "ch")
OCR_VERSION = os.environ.get("OCR_VERSION", "PP-OCRv5")

router = APIRouter(prefix="/ocr", tags=["OCR"])

ocr = PaddleOCR(
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
    lang=OCR_LANGUAGE,
    ocr_version=OCR_VERSION
)


def _np_to_list(value):
    """Convert numpy arrays to Python lists when needed, leave other types unchanged."""
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value


def extract_ocr_data(result):
    """
    Extract the required fields from PaddleOCR's prediction result:
    Returns data in the format: [{ 'input_path': str, 'rec_texts': list[str], 'rec_boxes': list }]
    Supports multiple possible formats:
    1. {'res': {...}}  # single result
    2. [{'res': {...}}, {'res': {...}}]  # multiple results
    3. Old format: list of objects with attributes input_path / rec_texts / rec_boxes
    4. Direct dict {...}
    """

    debug = os.environ.get("OCR_DEBUG", "0") == "1"

    def _extract_from_dict(d: dict):
        if not isinstance(d, dict):
            return None
        core = d.get('res', d)  # Use 'res' if present, otherwise the dict itself
        if not isinstance(core, dict):
            return None
        input_path = core.get('input_path', '')
        rec_texts = core.get('rec_texts')
        if rec_texts is None:
            rec_texts = []
        rec_boxes = core.get('rec_boxes')
        if rec_boxes is None:
            rec_boxes = []
        # Only keep rec_texts if it’s a list/tuple (avoid misinterpreting numpy arrays)
        rec_texts = list(rec_texts) if isinstance(rec_texts, (list, tuple)) else []
        rec_boxes = _np_to_list(rec_boxes)
        return {
            'input_path': input_path,
            'rec_texts': rec_texts,
            'rec_boxes': rec_boxes
        }

    extracted = []

    # Case A: result is a list
    if isinstance(result, list):
        for item in result:
            data = None
            # dict situation
            if isinstance(item, dict):
                data = _extract_from_dict(item)
            else:  # Object with attributes
                input_path = getattr(item, 'input_path', '')
                rec_texts = getattr(item, 'rec_texts', []) or []
                rec_boxes = getattr(item, 'rec_boxes', []) or []
                rec_boxes = _np_to_list(rec_boxes)
                if rec_texts or rec_boxes or input_path:
                    data = {
                        'input_path': input_path,
                        'rec_texts': list(rec_texts) if isinstance(rec_texts, (list, tuple)) else [],
                        'rec_boxes': rec_boxes
                    }
            if data:
                extracted.append(data)
        if extracted:
            return extracted

    # Case B: result is a dict
    if isinstance(result, dict):
        data = _extract_from_dict(result)
        if data:
            return [data]

    # Unknown case — return empty structure for frontend safety
    if debug:
        print(f"[extract_ocr_data] Unrecognized result type: {type(result)}")
    return [{'input_path': '', 'rec_texts': [], 'rec_boxes': []}]


@router.get('/predict-by-path', response_model=RestfulModel, summary="Recognize text from a local image path")
def predict_by_path(image_path: str):
    result = ocr.predict(input=image_path)
    # Extracting key data: input_path, rec_texts, rec_boxes
    result_data = extract_ocr_data(result)
    restfulModel = RestfulModel(
        resultcode=200, message="Success", data=result_data, cls=OCRModel)
    return restfulModel


@router.post('/predict-by-base64', response_model=RestfulModel, summary="Recognize text from base64-encoded image data")
def predict_by_base64(base64model: Base64PostModel):
    img = base64_to_ndarray(base64model.base64_str)

    # Save as temporary file since PaddleOCR’s predict() expects a file path
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
        import cv2
        cv2.imwrite(tmp_file.name, img)
        result = ocr.predict(input=tmp_file.name)
        os.unlink(tmp_file.name)  # Delete temp file

    # Extract key data: input_path, rec_texts, rec_boxes
    result_data = extract_ocr_data(result)
    restfulModel = RestfulModel(
        resultcode=200, message="Success", data=result_data, cls=OCRModel)
    return restfulModel


@router.post('/predict-by-file', response_model=RestfulModel, summary="Recognize text from uploaded image file")
async def predict_by_file(file: UploadFile):
    restful_model: RestfulModel = RestfulModel()
    if file.filename.endswith((".jpg", ".png", ".jpeg", ".bmp", ".tiff")):  # Supported formats
        restfulModel.resultcode = 200
        restfulModel.message = file.filename
        file_data = file.file
        file_bytes = file_data.read()

        # Save as temporary file
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
            tmp_file.write(file_bytes)
            tmp_file.flush()
            result = ocr.predict(input=tmp_file.name)
            os.unlink(tmp_file.name)  # Delete temp file

        # Extract key data: input_path, rec_texts, rec_boxes
        result_data = extract_ocr_data(result)
        restfulModel.data = result_data
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a supported image format (.jpg, .png, .jpeg, .bmp, .tiff)"
        )
    return restfulModel


@router.get('/predict-by-url', response_model=RestfulModel, summary="Recognize text from image URL")
async def predict_by_url(imageUrl: str):
    # Predict directly using the image URL
    result = ocr.predict(input=imageUrl)
    # Extract key data: input_path, rec_texts, rec_boxes
    result_data = extract_ocr_data(result)
    restfulModel = RestfulModel(
        resultcode=200, message="Success", data=result_data)
    return restfulModel
