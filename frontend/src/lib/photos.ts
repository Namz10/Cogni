const LONG_EDGE = 1400; // what the reader model needs, and six fit in one request

/** Shrinks a photo in the browser, which also drops its location data before it leaves the phone. */
export async function shrink(file: File): Promise<Blob> {
  const image = await createImageBitmap(file, { imageOrientation: "from-image" }).catch(() => null);
  if (!image) throw new Error("I couldn't open that photo. Use a JPEG or PNG photo, or a PDF.");
  const scale = Math.min(1, LONG_EDGE / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d")!.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  const out = await new Promise<Blob | null>((done) => canvas.toBlob(done, "image/jpeg", 0.85));
  if (!out) throw new Error("I couldn't prepare that photo. Try another.");
  return out;
}
