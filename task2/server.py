from socket import socket, AF_INET, SOCK_STREAM
from urllib.parse import unquote, parse_qs
import os

PORT = 9956  
BASE_DIR = os.path.dirname(__file__)  # Path to current script
HTML_DIR = os.path.join(BASE_DIR, 'html') # Folder for HTML pages
CSS_DIR = os.path.join(BASE_DIR, 'css') # Folder for CSS files
IMG_DIR = os.path.join(BASE_DIR, 'images') # Folder for images
VID_DIR = os.path.join(BASE_DIR, 'videos') # Folder for videos

def main():
    # Create a TCP socket using IPv4
    server_socket = socket(AF_INET, SOCK_STREAM)
    server_socket.bind(('', PORT))  # Bind to all interfaces on given port
    server_socket.listen(5)  # Allow up to 5 queued connections
    print(f"Server running on http://localhost:{PORT}")

    while True:
        client_socket, address = server_socket.accept() # Accept new client
        print(f"\n Client connected from: {address}")
        request = client_socket.recv(2048).decode() # Receive HTTP request

        if not request:
            client_socket.close()
            continue

        print("HTTP Request Details:")
        print(request)

        request_path = parse_request_path(request) # Extract the URL path
        handle_request(request_path, client_socket, address) # Respond
        client_socket.close()
        print("Connection closed\n")

def parse_request_path(request):  # PARSE URL PATH FROM HTTP REQUEST
    lines = request.splitlines()
    if lines:
        parts = lines[0].split() # Split the first line
        if len(parts) > 1:
            return unquote(parts[1]) # Return the URL path (decoded)
    return "/"

def handle_request(request_path, client_socket, address): # HANDLE ALL INCOMING REQUESTS
    content_type = "text/html" # Default content type

    #Handle form-based search:
    if request_path.startswith('/search?'):
        query = request_path.split('?', 1)[1]
        params = parse_qs(query)
        filename = params.get('file', [''])[0].strip()
        ftype = params.get('type', [''])[0].strip()

        # If input is invalid, return 404
        if not filename or not ftype:
            send_not_found(client_socket, address, request_path)
            return

        filename = os.path.basename(filename) # Sanitize filename
        subdir = IMG_DIR if ftype == 'image' else VID_DIR
        file_path = os.path.join(subdir, filename)

        print(f"🔍 Looking for: {file_path}")

        if os.path.exists(file_path):
            # File found → serve it
            if ftype == 'image':
                content_type = 'image/png' if filename.endswith('.png') else 'image/jpeg'
            else:
                content_type = 'video/mp4'

            with open(file_path, 'rb') as f:
                content = f.read()

            header = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: {content_type}\r\n"
                f"Content-Length: {len(content)}\r\n"
                "Connection: close\r\n\r\n"
            ).encode()

            client_socket.sendall(header + content)
            print(f"200 OK - Sent {filename}")
        else:
            #File not found → redirect to Google or YouTube
            if ftype == 'image':
                redirect_url = f"https://www.google.com/search?q={filename}&tbm=isch"
            else:
                redirect_url = f"https://www.youtube.com/results?search_query={filename}"

            response = (
                "HTTP/1.1 307 Temporary Redirect\r\n"
                f"Location: {redirect_url}\r\n"
                "Connection: close\r\n\r\n"
            ).encode()

            client_socket.sendall(response)
            print(f"307 Redirect → {redirect_url}")
        return

    #Handle static files (HTML, CSS, images, videos)
    if request_path in ['/', '/en', '/index.html', '/main_en.html']:
        file_path = os.path.join(HTML_DIR, 'main_en.html')
    elif request_path in ['/ar', '/main_ar.html']:
        file_path = os.path.join(HTML_DIR, 'main_ar.html')
    elif request_path.startswith('/images/'):
        file_path = os.path.join(IMG_DIR, request_path.split('/')[-1])
    elif request_path.startswith('/videos/'):
        file_path = os.path.join(VID_DIR, request_path.split('/')[-1])
    elif request_path.startswith('/css/'):
        file_path = os.path.join(CSS_DIR, request_path.split('/')[-1])
    elif request_path.startswith('/mySite_') and request_path.endswith('.html'):
        file_path = os.path.join(HTML_DIR, request_path.lstrip('/'))
    else:
        file_path = os.path.join(BASE_DIR, request_path.lstrip("/"))

    # Detect content type based on file extension
    if file_path.endswith('.html'):
        content_type = 'text/html'
    elif file_path.endswith('.css'):
        content_type = 'text/css'
    elif file_path.endswith('.png'):
        content_type = 'image/png'
    elif file_path.endswith(('.jpg', '.jpeg')):
        content_type = 'image/jpeg'
    elif file_path.endswith('.mp4'):
        content_type = 'video/mp4'

    #If file exists → serve it
    if os.path.exists(file_path):
        with open(file_path, 'rb') as f:
            content = f.read()
        header = (
            f"HTTP/1.1 200 OK\r\n"
            f"Content-Type: {content_type}\r\n"
            f"Content-Length: {len(content)}\r\n"
            "Connection: close\r\n\r\n"
        ).encode()
        client_socket.sendall(header + content)
        print(f"200 OK → {request_path}")
    else:
        send_not_found(client_socket, address, request_path)

def send_not_found(client_socket, address, path):#HANDLE 404 NOT FOUND
    html = (
        "<html><head><title>Error 404</title></head>"
        "<body><h1 style='color:red;'>The file is not found</h1>"
        f"<p>Client IP: {address[0]}, Port: {address[1]}</p>"
        "</body></html>"
    ).encode()

    header = (
        "HTTP/1.1 404 Not Found\r\n"
        "Content-Type: text/html\r\n"
        f"Content-Length: {len(html)}\r\n"
        "Connection: close\r\n\r\n"
    ).encode()

    client_socket.sendall(header + html)
    print(f"404 Not Found :( → {path}")
    
if __name__ == "__main__":
    main()
