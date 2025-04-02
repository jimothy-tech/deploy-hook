import os
import paramiko
import paramiko.ssh_exception
from scp import SCPClient
import argparse
import traceback
from dotenv import load_dotenv
from getpass import getpass


load_dotenv(override=True)

# Constants
REMOTE_SERVER_IP = os.getenv("PROD_REMOTE_SERVER_IP")  # Replace with your server's IP
USERNAME = os.getenv("PROD_USERNAME")  # Replace with your server username
PROJECT_BUILD_FOLDER = os.getenv(
    "PROD_PROJECT_BUILD_FOLDER"
)  # Path to your project build folder
REMOTE_DEPLOYMENT_PATH = os.getenv(
    "PROD_REMOTE_DEPLOYMENT_PATH"
)  # Adjust to your remote path
SSH_KEY_PATH = os.getenv("PROD_SSH_KEY_PATH")  # Path to your SSH key
PORT = 22
with open(".deployignore", "r") as f:
    IGNORE = [line.strip() for line in f.readlines()]


def deploy_to_remote(verbose=False):
    ssh_client = paramiko.SSHClient()
    ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        key = paramiko.RSAKey.from_private_key_file(SSH_KEY_PATH)
    except paramiko.ssh_exception.SSHException:
        print("WARNING: There was an issue with using private key to connect!")
        key = None

    try:
        if key:
            ssh_client.connect(
                hostname=REMOTE_SERVER_IP, username=USERNAME, pkey=key, port=PORT
            )
        else:
            password = getpass("Please enter password for server:")
            ssh_client.connect(
                hostname=REMOTE_SERVER_IP,
                username=USERNAME,
                password=password,
                port=PORT,
            )

        # Pre-Deployment Cleanup
        if verbose:
            print("Cleaning up old deployment...")
        ssh_client.exec_command(f"rm -rf {REMOTE_DEPLOYMENT_PATH}/*")

        # File Transfer (SCP)
        if verbose:
            print("Transferring build files...")
        with SCPClient(ssh_client.get_transport()) as scp:
            for file in os.listdir(PROJECT_BUILD_FOLDER):
                if file in IGNORE:
                    continue
                scp.put(
                    os.path.join(PROJECT_BUILD_FOLDER, file),
                    recursive=True,
                    remote_path=REMOTE_DEPLOYMENT_PATH,
                )
                if verbose:
                    print(f"Transferred {file}")

        # Restart Nginx
        if verbose:
            print("Restarting Nginx...")
        ssh_client.exec_command("sudo service nginx restart")

    except paramiko.AuthenticationException:
        print("Authentication failed. Check username, password, or SSH key.")
    except paramiko.SSHException as error:
        print(f"SSH Error: {error}")
    except Exception as error:
        print(f"An error occurred: {error}")
        traceback.print_stack()

    finally:
        ssh_client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Deployment Script")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    args = parser.parse_args()

    deploy_to_remote(verbose=args.verbose)
