import requests
from typing import Optional, Dict, Any


def post_image(url: str, image_path: str, field_name: str = 'image', extra: Optional[Dict[str, str]] = None, timeout: int = 30) -> Dict[str, Any]:
    """POST an image file to `url` as multipart/form-data.

    Returns the parsed JSON response on success. Raises requests.HTTPError on non-2xx.

    - `url`: full endpoint URL (e.g. http://localhost:5000/upload)
    - `image_path`: path to the image file to send
    - `field_name`: form field name expected by the server (defaults to 'image')
    - `extra`: optional form fields to include
    - `timeout`: request timeout in seconds
    """
    files = {field_name: open(image_path, 'rb')}
    data = extra or {}
    try:
        resp = requests.post(url, files=files, data=data, timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    finally:
        try:
            files[field_name].close()
        except Exception:
            pass


if __name__ == '__main__':
    # Quick manual test example (adjust URL and path)
    import sys
    if len(sys.argv) < 3:
        print('Usage: python src/upload_client.py <url> <image_path>')
        sys.exit(1)

    url = sys.argv[1]
    image_path = sys.argv[2]
    print(post_image(url, image_path))
