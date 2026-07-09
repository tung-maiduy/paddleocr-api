# PaddleOCRAPI

A simple way to deploy `PaddleOCR` based on `FastAPI`.

## Features

- [x] Local path image recognition
- [x] Base64 data recognition
- [x] Upload file recognition

## Deployment Methods

### Deploy Directly

1. Copy the project to the deployment path

   ```shell
   git clone <repository-url>
   ```

2. (Optional) Create new virtual environment to avoid dependency conflicts

3. Install required dependencies

   ```shell
   pip3 install -r requirements.txt
   ```

4. Run FastAPI

   ```shell
   uvicorn main:app --host 0.0.0.0
   ```

### Docker Deployment

Test completed in `Centos 7`, `Ubuntu 20.04`, `Ubuntu 22.04`, `Windows 10`, `Windows 11`, requires `Docker` to be
installed.

1. Copy the project to the deployment path

   ```shell
   git clone <repository-url>
   ```

2. Building a Docker Image

   ```shell
   docker build -t <image_name>:<image_tag> .
   ```

3. Edit `docker-compose.yml`

   ```yaml
   services:

     paddleocr:
       build: .
       container_name: paddleocr-api # Custom Container Name
       image: <image_name>:<image_tag> # Customized Image Name & Tag in Step 2
       environment:
         - TZ=Asia/Ho_Chi_Minh
         - OCR_LANGUAGE=vi # support 110 languages. refer to https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.en.md#4-supported-languages-and-abbreviations
         - OCR_VERSION=PP-OCRv5
       ports:
        - "8000:8000" # Customize the service exposure port, 8000 is the default FastAPI port, do not modify
       restart: unless-stopped
   ```

4. Create the Docker container and run

   ```shell
   docker compose up -d
   ```

5. Swagger Page at `localhost:<port>/docs`

## Screenshots

![Swagger](screenshots/Swagger.png)

## Todo

- [x] Support PP-OCRv5
- [ ] GPU mode
- [x] Image url recognition

## License

**PaddleOCRAPI** is licensed under the MIT license. Refer
to [LICENSE](LICENSE) for more information.
