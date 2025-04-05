FROM ubuntu:latest

#Install curl, Node.js and git
RUN apt-get update && apt-get install -y curl git \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && curl -sSf https://rye.astral.sh/get | RYE_INSTALL_OPTION="--yes" bash \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs 

# Set PATH for rye
ENV PATH="/root/.rye/bin:/root/.rye/shims:${PATH}"

#set git ssh command variable to make git use ssh key
ENV GIT_SSH_COMMAND="ssh -i /.ssh/github-convo -o StrictHostKeyChecking=no"

# Create and set working directory
WORKDIR /app

# Copy the application
COPY . .

# Create mount point for frontend code
VOLUME ["/frontend"]

# Create mount point for backend code
VOLUME ["/backend"]

#Create mount point for ssh keys
VOLUME ["/.ssh"]

# Configure git to trust the mounted code directory
RUN git config --global --add safe.directory /code

# Install dependencies
RUN rye sync

# Run the gunicorn wsgi server
CMD ["rye", "run", "gunicorn", "--workers", "3", "--timeout", "900", "--bind", "0.0.0.0:4500", "src.convo_deploy_hook.run:app"]