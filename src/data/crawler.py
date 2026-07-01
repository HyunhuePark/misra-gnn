import os
import requests
import json
import time
import argparse

def search_c_repositories(token=None, max_repos=10):
    """
    Search GitHub for C repositories with MIT, Apache-2.0, or BSD licenses.
    """
    headers = {
        'Accept': 'application/vnd.github.v3+json'
    }
    if token:
        headers['Authorization'] = f'token {token}'
    
    # Query: C language, MIT/Apache/BSD license
    query = 'language:c license:mit license:apache-2.0 license:bsd'
    url = f'https://api.github.com/search/repositories?q={query}&sort=stars&order=desc'
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 403:
            print("Rate limit exceeded for search API. Please provide a GitHub Token via --token.")
            return []
        if response.status_code != 200:
            print(f"Error searching repositories: {response.status_code} - {response.text}")
            return []
        
        items = response.json().get('items', [])
        return items[:max_repos]
    except Exception as e:
        print(f"Exception during repository search: {e}")
        return []

def download_c_files_from_repo(repo_full_name, default_branch, download_dir, token=None, max_files=5):
    """
    Find and download C files (.c) from a specific repository using the Git Trees API.
    This does not require authentication for public repos, unlike Search Code API.
    """
    headers = {
        'Accept': 'application/vnd.github.v3+json'
    }
    if token:
        headers['Authorization'] = f'token {token}'
        
    # Get the repository tree recursively
    url = f'https://api.github.com/repos/{repo_full_name}/git/trees/{default_branch}?recursive=1'
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 403:
            print("Rate limit reached. Sleeping for 15 seconds...")
            time.sleep(15)
            response = requests.get(url, headers=headers)
            
        if response.status_code != 200:
            print(f"Error fetching tree for {repo_full_name}: {response.status_code}")
            return 0
            
        tree = response.json().get('tree', [])
        # Filter files ending with .c
        c_files = [item for item in tree if item.get('type') == 'blob' and item.get('path', '').endswith('.c')]
        
        downloaded = 0
        for item in c_files[:max_files]:
            path = item['path']
            # Raw github URL
            raw_url = f'https://raw.githubusercontent.com/{repo_full_name}/{default_branch}/{path}'
            
            # Create a safe local file name
            safe_path = path.replace('/', '_')
            safe_repo_name = repo_full_name.replace('/', '_')
            file_name = f"{safe_repo_name}_{safe_path}"
            dest_path = os.path.join(download_dir, file_name)
            
            try:
                file_response = requests.get(raw_url, headers=headers)
                if file_response.status_code == 200:
                    # Create subdirectories if necessary (though we flat-name them)
                    with open(dest_path, 'w', encoding='utf-8') as f:
                        f.write(file_response.text)
                    print(f"  Successfully downloaded: {path} -> {file_name}")
                    downloaded += 1
                else:
                    print(f"  Failed to download {raw_url}: {file_response.status_code}")
            except Exception as e:
                print(f"  Error downloading {raw_url}: {e}")
                
            time.sleep(1) # Prevent abuse rate limit
            
        return downloaded
    except Exception as e:
        print(f"Exception while retrieving files from {repo_full_name}: {e}")
        return 0

def main():
    parser = argparse.ArgumentParser(description="GitHub C Code Crawler")
    parser.add_argument("--token", help="GitHub Personal Access Token for higher rate limits")
    parser.add_argument("--dest", default="data/raw", help="Destination directory for raw C files")
    parser.add_argument("--repos", type=int, default=3, help="Number of repositories to search")
    parser.add_argument("--files", type=int, default=5, help="Max files to download per repository")
    
    args = parser.parse_args()
    
    os.makedirs(args.dest, exist_ok=True)
    
    print(f"Starting GitHub C crawler. Target: {args.repos} repos, max {args.files} files/repo.")
    print("Searching repositories...")
    repos = search_c_repositories(args.token, args.repos)
    print(f"Found {len(repos)} repositories to process.")
    
    total_downloaded = 0
    for repo in repos:
        name = repo['full_name']
        default_branch = repo.get('default_branch', 'main')
        license_info = repo.get('license', {}).get('key', 'unknown')
        print(f"\nProcessing {name} (Branch: {default_branch}, License: {license_info})...")
        downloaded = download_c_files_from_repo(name, default_branch, args.dest, args.token, args.files)
        total_downloaded += downloaded
        time.sleep(2) # Cooldown between repositories
        
    print(f"\nCrawling finished. Total files downloaded: {total_downloaded}")

if __name__ == "__main__":
    main()
