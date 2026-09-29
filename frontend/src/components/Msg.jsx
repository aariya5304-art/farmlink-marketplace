export default function Msg({ error, info }) {
  if (error) return <p className="err">{error}</p>;
  if (info) return <p className="ok">{info}</p>;
  return null;
}
