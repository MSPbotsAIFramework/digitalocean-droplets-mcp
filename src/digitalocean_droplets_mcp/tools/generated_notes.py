"""Per-tool wording and response limits for the spec-generated tools (read by generated.py)."""

# every generated tool is not yet tested with a live account
UNTESTED = True

# values that may hold credentials (cloud-init user_data in autoscale templates, passwords, keys, tokens) are never returned
DROP_FIELDS = ("user_data", "password", "root_password", "private_key", "secret", "token", "access_token")
DROP_PATTERN = r"password|passphrase|secret|token|private_?key|user[_-]?data"
DROP_FIELDS = DROP_FIELDS + ("user-data",)

PAGING_PARAMS = (("per_page", "page"),)

# what a change does and whether it can be undone
EFFECTS = {
    'digitalocean_one_clicks_install_kubernetes':
        'Installs 1-Click applications on a Kubernetes cluster (changes the cluster). Removing them again needs separate cluster actions.',
    'digitalocean_droplets_create':
        'Creates one or more billable Droplets. Can be undone only by destroying them (their data is then lost).',
    'digitalocean_droplets_destroy_by_tag':
        'Destroys EVERY Droplet carrying the tag. Irreversible: the Droplets and their data cannot be recovered.',
    'digitalocean_droplets_destroy':
        'Destroys one Droplet. Irreversible: the Droplet and its data cannot be recovered (snapshots and backups remain).',
    'digitalocean_droplet_actions_post':
        'Runs an action on one Droplet (power, reboot, resize, rebuild, restore, snapshot, ...). Some actions destroy or overwrite disk data (rebuild, restore, resize disk) and cannot be undone.',
    'digitalocean_droplet_actions_post_by_tag':
        'Runs an action on EVERY Droplet with the tag (power, snapshot, backups, ...). Power-off or similar actions interrupt services; some cannot be undone.',
    'digitalocean_droplets_destroy_with_associated_resources__1c31f8':
        'Destroys the Droplet and only the listed associated resources (volumes, snapshots, floating IPs). Irreversible.',
    'digitalocean_droplets_destroy_with_associated_resources__dcb5bc':
        'Destroys the Droplet and ALL its associated resources (volumes, snapshots, floating IPs). Irreversible.',
    'digitalocean_droplets_destroy_retry_with_associated_resources':
        'Retries a failed destroy-with-associated-resources, continuing the irreversible deletion.',
    'digitalocean_autoscalepools_create':
        'Creates an autoscale pool that launches and bills Droplets automatically. Undo by deleting the pool.',
    'digitalocean_autoscalepools_update':
        'Replaces the autoscale pool configuration (PUT); fields left out may be reset. The previous configuration is not kept.',
    'digitalocean_autoscalepools_delete':
        'Deletes the autoscale pool and destroys its Droplets. Irreversible.',
    'digitalocean_autoscalepools_delete_dangerous':
        'Deletes the autoscale pool and ALL its Droplets and associated resources. Irreversible.',
    'digitalocean_images_create_custom':
        'Imports a custom image from a URL (uses account storage; deletable afterwards).',
    'digitalocean_images_update':
        'Replaces the name, description or distribution of an image (PUT). The old values are not kept.',
    'digitalocean_images_delete':
        'Deletes a custom image or snapshot image. Irreversible.',
    'digitalocean_images_post_account_transfer_create':
        'Starts a transfer of the image to another account. Can be cancelled until accepted.',
    'digitalocean_images_post_account_transfer_accept':
        'Accepts an incoming image transfer; the image moves into this account.',
    'digitalocean_images_post_account_transfer_cancel':
        'Cancels an outgoing image transfer. A new transfer is needed to resume.',
    'digitalocean_images_post_account_transfer_decline':
        'Declines an incoming image transfer. The sender must start a new one.',
    'digitalocean_image_actions_post':
        'Runs an action on an image (convert to snapshot, transfer to another region). Transfers use storage and cannot be cancelled once started.',
    'digitalocean_snapshots_delete':
        'Deletes a snapshot. Irreversible.',
    'digitalocean_snapshots_delete_region':
        'Removes the snapshot from one region only. Irreversible for that copy.',
    'digitalocean_volumes_create':
        'Creates a billable block storage volume. Undo by deleting the volume.',
    'digitalocean_volumes_delete_by_name':
        'Deletes the volume with the given name in a region. Irreversible: its data is lost.',
    'digitalocean_volume_actions_post':
        'Attaches, detaches or resizes a volume by name and region. Resizing cannot be undone; detaching a mounted volume can corrupt data.',
    'digitalocean_volume_snapshots_delete_by_id':
        'Deletes a volume snapshot. Irreversible.',
    'digitalocean_volumes_delete':
        'Deletes a volume. Irreversible: its data is lost (snapshots remain).',
    'digitalocean_volume_actions_post_by_id':
        'Attaches, detaches or resizes a volume. Resizing cannot be undone; detaching a mounted volume can corrupt data.',
    'digitalocean_volume_snapshots_create':
        'Creates a billable snapshot of a volume. Undo by deleting the snapshot.',
}

# dropped from the served set: the vendor header X-Dangerous must be sent as `true`; kept out until re-checked
EXCLUDED = {
    'digitalocean_droplets_destroy_with_associated_resources__dcb5bc': 'QA drop: X-Dangerous header handling not yet re-verified',
    'digitalocean_autoscalepools_delete_dangerous': 'QA drop: X-Dangerous header handling not yet re-verified',
}


def reject(op, args):
    """Refuse the X-Dangerous deletes locally unless the acknowledgement is true."""
    if any(p.get("wire") == "X-Dangerous" for p in op["params"]) and args.get("x_dangerous") is not True:
        return "x_dangerous must be true to run this delete; nothing was sent"
    return None
