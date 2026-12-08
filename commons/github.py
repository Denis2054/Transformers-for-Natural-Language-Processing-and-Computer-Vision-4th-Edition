import requests

# Public repository: no token needed.
REPO_BASE_URL = "https://raw.githubusercontent.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/main"


def download(folder, filename):
    """
    Downloads a file from the public GitHub repository.
    """
    # 1. Construct the raw URL (main branch)
    url = f"{REPO_BASE_URL}/{folder}/{filename}"

    # 2. Download and save the file (binary-safe, so images and data files are not corrupted)
    response = requests.get(url, timeout=60)
    if response.status_code == 200:
        with open(filename, 'wb') as f:
            f.write(response.content)
        print(f"Successfully downloaded {filename} from {folder}/")
    else:
        print(f"Failed to download {filename}. Status code: {response.status_code}")
        print(f"Attempted URL: {url}")
