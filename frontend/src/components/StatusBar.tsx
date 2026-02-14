interface Props {
  processed: number;
  total: number;
}

export default function StatusBar({ processed, total }: Props) {
  const percent = total === 0 ? 0 : Math.round((processed / total) * 100);

  return (
    <div>
      Processing: {processed}/{total} ({percent}%)
    </div>
  );
}
