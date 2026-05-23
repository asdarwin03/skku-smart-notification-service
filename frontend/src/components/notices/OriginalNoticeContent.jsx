export function OriginalNoticeContent({ notice }) {
  if (notice.content_html) {
    return <div className="skku-original" dangerouslySetInnerHTML={{ __html: notice.content_html }} />;
  }
  return <p>{notice.content}</p>;
}
