FROM ubuntu:latest

#Install curl, Node.js, git, docker, and docker compose
RUN apt-get update && apt-get install -y curl git \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && curl -sSf https://rye.astral.sh/get | RYE_INSTALL_OPTION="--yes" bash \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && apt-get install ca-certificates curl \
    && install -m 0755 -d /etc/apt/keyrings \
    && curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc \
    && chmod a+r /etc/apt/keyrings/docker.asc \
    && echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
    $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | \
    tee /etc/apt/sources.list.d/docker.list > /dev/null \
    && apt-get update \
    && apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Set PATH for rye
ENV PATH="/root/.rye/bin:/root/.rye/shims:${PATH}"

#set git ssh command variable to make git use ssh key
ENV GIT_SSH_COMMAND="ssh -i /.ssh/github-convo -o StrictHostKeyChecking=no"

# Create and set working directory
WORKDIR /app

# Copy the application
COPY . .

# Create mount points for frontend, backend, and ssh keys
VOLUME ["/frontend", "/backend", "/.ssh"]

# Configure git to trust the mounted code directory
RUN git config --global --add safe.directory /frontend
RUN git config --global --add safe.directory /backend

# Install dependencies
RUN rye sync

# Run the gunicorn wsgi server
CMD ["rye", "run", "gunicorn", "--workers", "3", "--timeout", "900", "--bind", "0.0.0.0:4500", "src.convo_deploy_hook.run:app"]