import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Document, Page, pdfjs } from "react-pdf";
import { useQueryClient } from "@tanstack/react-query";
import { api, useGet } from "../../api/hooks";
import { Highlight, Meter, PageHead, Spinner, fromNow, pretty } from "../../components/ui";

pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();

const isDirectVideo = (url) => /\.(mp4|webm|ogg|mov)(\?|$)/i.test(url || "");

/**
 * Saves progress at most every few seconds and once more when leaving,
 * so reading state survives closing the tab.
 */
function useProgressSaver(materialId) {
  const qc = useQueryClient();
  const pending = useRef(null);
  const timer = useRef(null);

  const flush = useCallback(() => {
    if (!pending.current) return;
    const body = pending.current;
    pending.current = null;
    api.post(`/materials/${materialId}/progress/`, body).then(() => {
      qc.invalidateQueries({ queryKey: ["material", materialId] });
      qc.invalidateQueries({ queryKey: ["dashboard-student"] });
    });
  }, [materialId, qc]);

  const save = useCallback(
    (progress, position) => {
      pending.current = { progress: Math.round(Math.min(100, Math.max(0, progress)) * 100) / 100, position };
      clearTimeout(timer.current);
      timer.current = setTimeout(flush, 2500);
    },
    [flush],
  );

  useEffect(() => () => { clearTimeout(timer.current); flush(); }, [flush]);
  return save;
}

function TextReader({ material, save }) {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    const saved = material.reading_state?.position?.scroll;
    if (el && saved) el.scrollTop = saved * (el.scrollHeight - el.clientHeight);
    // Short texts that fit without scrolling count as read on open.
    if (el && el.scrollHeight <= el.clientHeight + 4) save(100, { scroll: 1 });
  }, [material.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const onScroll = (e) => {
    const el = e.currentTarget;
    const frac = el.scrollTop / Math.max(1, el.scrollHeight - el.clientHeight);
    save(frac * 100, { scroll: Number(frac.toFixed(3)) });
  };
  return (
    <div className="text-reader" ref={ref} onScroll={onScroll} tabIndex={0} aria-label="Document text">
      {material.content.split(/\n{2,}/).map((para, i) => (
        <p key={i}>{para}</p>
      ))}
    </div>
  );
}

function PdfReader({ material, save }) {
  const [pages, setPages] = useState(0);
  const [page, setPage] = useState(material.reading_state?.position?.page || 1);
  const [width, setWidth] = useState(720);
  const box = useRef(null);

  useEffect(() => {
    const measure = () => box.current && setWidth(Math.min(860, box.current.clientWidth - 40));
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, []);

  const go = (p) => {
    const next = Math.min(Math.max(1, p), pages);
    setPage(next);
    save((next / pages) * 100, { page: next });
  };

  return (
    <>
      <div className="pdf-stage" ref={box}>
        <Document
          file={material.file}
          onLoadSuccess={({ numPages }) => {
            setPages(numPages);
            const start = Math.min(page, numPages);
            setPage(start);
            save((start / numPages) * 100, { page: start });
          }}
          loading={<Spinner />}
          error={<p className="notice error">This PDF could not be displayed. Use “Download” instead.</p>}
        >
          <Page pageNumber={page} width={width} renderTextLayer={false} renderAnnotationLayer={false} />
        </Document>
      </div>
      {pages > 0 && (
        <div className="pdf-controls">
          <button className="btn secondary small" onClick={() => go(page - 1)} disabled={page <= 1}>Previous page</button>
          <span>Page {page} of {pages}</span>
          <button className="btn secondary small" onClick={() => go(page + 1)} disabled={page >= pages}>Next page</button>
        </div>
      )}
    </>
  );
}

function VideoPlayer({ material, save }) {
  const src = material.file || material.external_url;
  const ref = useRef(null);
  if (!isDirectVideo(src)) {
    return (
      <div className="video-stage">
        <iframe src={src} title={material.title} allow="autoplay; fullscreen" allowFullScreen />
      </div>
    );
  }
  return (
    <div className="video-stage">
      <video
        ref={ref}
        src={src}
        controls
        preload="metadata"
        onLoadedMetadata={(e) => {
          const t = material.reading_state?.position?.time;
          if (t && t < e.currentTarget.duration - 2) e.currentTarget.currentTime = t;
        }}
        onTimeUpdate={(e) => {
          const v = e.currentTarget;
          if (v.duration) save((v.currentTime / v.duration) * 100, { time: Math.round(v.currentTime * 10) / 10 });
        }}
        onEnded={() => save(100, { time: 0 })}
      />
    </div>
  );
}

export default function MaterialViewer() {
  const { materialId } = useParams();
  const { data: m, isLoading, error } = useGet(["material", materialId], `/materials/${materialId}/`);
  const save = useProgressSaver(materialId);
  const tracked = useRef(false);
  const [live, setLive] = useState(null);

  const saveAndShow = useCallback((p, pos) => {
    setLive((prev) => Math.max(prev ?? 0, p));
    save(p, pos);
  }, [save]);

  useEffect(() => {
    if (!m || tracked.current) return;
    tracked.current = true;
    api.post(`/materials/${m.id}/track/`, { interaction_type: "READ" });
    if (m.document_type === "IMAGE") save(100, {});
  }, [m, save]);

  if (isLoading) return <Spinner />;
  if (error) return <p className="notice error">This document isn't available. Check that you're enrolled in its course.</p>;

  const progress = Math.max(Number(m.reading_state?.progress || 0), live || 0);
  const download = () => api.post(`/materials/${m.id}/track/`, { interaction_type: "DOWNLOAD" });
  const isPdf = m.file && /\.pdf$/i.test(m.file);

  let stage;
  if (m.document_type === "TEXT") stage = <TextReader material={m} save={saveAndShow} />;
  else if ((m.document_type === "PDF" || m.document_type === "LAB") && isPdf) stage = <PdfReader material={m} save={saveAndShow} />;
  else if (m.document_type === "VIDEO") stage = <VideoPlayer material={m} save={saveAndShow} />;
  else if (m.document_type === "IMAGE") stage = <img src={m.file || m.external_url} alt={m.title} style={{ display: "block", margin: "0 auto" }} />;
  else stage = (
    <div className="empty" style={{ margin: 24 }}>
      <p>This file opens outside the browser. Download it, then mark it as done when you've worked through it.</p>
    </div>
  );

  return (
    <>
      <PageHead
        crumbs={[["My courses", "/student"], [m.course_title, `/courses/${m.course}`], [m.title]]}
        title={<Highlight progress={progress}>{m.title}</Highlight>}
        intro={m.document_type !== "TEXT" ? m.content : null}
      />
      <div className="viewer">
        <div className="viewer-stage">{stage}</div>
        <aside className="viewer-aside">
          <div className="panel stack">
            <h3>Your progress</h3>
            <Meter value={progress} />
            <p className="faint">
              {m.reading_state ? `Last opened ${fromNow(m.reading_state.last_read_at)}.` : "First time here."}{" "}
              Your place is saved automatically.
            </p>
            {progress < 100 && (
              <button className="btn marker small" onClick={() => saveAndShow(100, m.reading_state?.position || {})}>
                Mark as done
              </button>
            )}
          </div>
          <div className="panel stack">
            <span className="type-chip" style={{ width: "fit-content" }}>{pretty(m.document_type)}</span>
            {m.file && (
              <a className="btn secondary small" href={m.file} download onClick={download}>Download</a>
            )}
            {m.external_url && (
              <a className="btn ghost small" href={m.external_url} target="_blank" rel="noreferrer">Open original link</a>
            )}
            <Link to={`/courses/${m.course}`} className="faint">Back to course</Link>
          </div>
        </aside>
      </div>
    </>
  );
}
