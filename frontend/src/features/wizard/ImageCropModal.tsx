import { useEffect, useRef, useState } from 'react'
import { Button, Modal } from '@/components/ui'

interface ImageCropModalProps {
  file: File | null
  onClose: () => void
  onConfirm: (croppedFile: File) => void
}

export function ImageCropModal({ file, onClose, onConfirm }: ImageCropModalProps) {
  const [zoom, setZoom] = useState(1)
  const [imgEl, setImgEl] = useState<HTMLImageElement | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)

  useEffect(() => {
    if (!file) {
      setImgEl(null)
      return
    }
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => setImgEl(img)
    img.src = url
    return () => URL.revokeObjectURL(url)
  }, [file])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas || !imgEl) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const size = 280
    canvas.width = size
    canvas.height = size
    ctx.clearRect(0, 0, size, size)

    const minDim = Math.min(imgEl.width, imgEl.height)
    const cropSize = minDim / zoom
    const sx = (imgEl.width - cropSize) / 2
    const sy = (imgEl.height - cropSize) / 2
    ctx.drawImage(imgEl, sx, sy, cropSize, cropSize, 0, 0, size, size)
  }, [imgEl, zoom])

  const handleSave = () => {
    const canvas = canvasRef.current
    if (!canvas || !file) return
    canvas.toBlob((blob) => {
      if (!blob) return
      const cropped = new File([blob], file.name.replace(/\.[^.]+$/, '.png'), {
        type: 'image/png',
      })
      onConfirm(cropped)
    }, 'image/png')
  }

  return (
    <Modal open={Boolean(file)} title="Crop Image (1:1)" onClose={onClose}>
      <div className="flex flex-col items-center gap-4">
        <canvas
          ref={canvasRef}
          className="rounded-xl border border-[var(--atelier-border)] bg-[var(--atelier-bg)]"
        />
        <label className="w-full text-xs text-[var(--atelier-muted)]">
          Zoom: {zoom.toFixed(2)}x
          <input
            type="range"
            min={1}
            max={2.5}
            step={0.05}
            value={zoom}
            onChange={(e) => setZoom(Number(e.target.value))}
            className="mt-1 w-full accent-[var(--atelier-primary)]"
          />
        </label>
        <div className="flex w-full justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={handleSave}>Crop & Upload</Button>
        </div>
      </div>
    </Modal>
  )
}
