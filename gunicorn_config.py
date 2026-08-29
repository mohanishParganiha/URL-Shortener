import multiprocessing

# server socket
bind = '0.0.0.0:8000'
backlog = 2048

# worker
worker = 2  # standard formula is (2 * CPU CORES) + 1
worker_class = 'sync'  # sync worker class for synchronous,
worker_connections = 1000  # max connection per worker
timeout = 3
keepalive = 2  # keep the same connection alive after worker finished , if the user request within 2 sec worker uses the same connection

# development convinience
reload = True

# logging
accesslog = '-'  # Log requests directly to the terminal stdout
errorlog = '-'   # Log errors directly to the terminal stderr
loglevel = 'info'

# process name
proc_name = 'URLShortener'

# daemon (background)
daemon = False

# permissions
user = None
group = None
