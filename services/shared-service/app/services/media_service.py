import cloudinary.uploader


def upload_media(file, media_type: str, group_id: int):

    resource_type = "image" if media_type == "image" else "video"

    result = cloudinary.uploader.upload(
        file.file,
        resource_type=resource_type,
        folder=f"circleup/groups/{group_id}"
    )

    return {
        "media_url": result["secure_url"],
        "public_id": result["public_id"],
        "media_type": media_type
    }

def delete_media(public_id: str, media_type: str):
    resource_type = "image" if media_type == "image" else "video"

    result = cloudinary.uploader.destroy(
        public_id,
        resource_type=resource_type
    )

    return result