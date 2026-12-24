import React, { useState } from 'react';
import Modal from './Modal';

/** Lưới ảnh, nhấn để xem phóng to. */
export default function PhotoGallery({ photos, emptyText = 'Chưa có ảnh.' }) {
  const [opened, setOpened] = useState(null);
  if (!photos.length) return <p className="text-sm text-slate-500">{emptyText}</p>;
  return (
    <>
      <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        {photos.map((photo) => (
          <button
            key={photo.id ?? photo.name}
            type="button"
            onClick={() => setOpened(photo)}
            aria-label={`Phóng to ảnh ${photo.name}`}
            className="overflow-hidden rounded-xl border border-slate-200 hover:border-brand-600"
          >
            <img src={photo.previewUrl} alt={photo.name} loading="lazy" className="h-28 w-full object-cover" />
          </button>
        ))}
      </div>
      <Modal isOpen={Boolean(opened)} onClose={() => setOpened(null)} title={opened?.name} maxWidth="max-w-4xl">
        <img src={opened?.previewUrl} alt={opened?.name} className="mx-auto max-h-[70vh] w-full object-contain" />
      </Modal>
    </>
  );
}
