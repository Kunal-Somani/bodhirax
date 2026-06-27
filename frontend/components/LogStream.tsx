interface LogStreamProps {
  streamUrl: string;
}

export function LogStream(props: LogStreamProps): null {
  void props.streamUrl;
  return null;
}
