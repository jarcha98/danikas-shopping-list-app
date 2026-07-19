import { useState } from "react";
import { itemInitial } from "../utils/itemDisplay";

function ItemThumb({ name, imageUrl, size = "md", checked = false }) {
  const sizeClass = size === "lg" ? "item-thumb--lg" : "item-thumb--md";
  const [imageFailed, setImageFailed] = useState(false);

  const showImage = imageUrl && !imageFailed;

  return (
    <div
      className={`item-thumb ${sizeClass}${checked ? " item-thumb--checked" : ""}${
        showImage ? " item-thumb--has-image" : ""
      }`}
      aria-hidden={!showImage}
    >
      {showImage ? (
        <img
          src={imageUrl}
          alt=""
          onError={() => setImageFailed(true)}
        />
      ) : (
        itemInitial(name)
      )}
    </div>
  );
}

export default ItemThumb;
