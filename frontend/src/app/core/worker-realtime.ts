interface WorkerConnection {
  socket: WebSocket;
  ready: Promise<void>;
}

export class WorkerRealtime {
  private connection?: WorkerConnection;

  constructor(
    private readonly url: string,
    private readonly onConnected: () => void,
    private readonly onDisconnected: () => void,
    private readonly onEvent: (type: string, data: object) => void
  ) {}

  start(deviceId: string, token: string): Promise<void> {
    if (this.connection) return this.connection.ready;

    const url = new URL(this.url);
    url.searchParams.set('deviceId', deviceId);
    const socket = new WebSocket(url, ['iot-fire', `jwt.${token}`]);
    const ready = new Promise<void>((resolve, reject) => {
      socket.onopen = () => {
        if (this.connection?.socket !== socket) return;
        resolve();
        this.onConnected();
      };
      socket.onmessage = event => {
        if (this.connection?.socket === socket) this.handleMessage(event.data);
      };
      socket.onclose = () => {
        if (this.connection?.socket !== socket) {
          resolve();
          return;
        }
        this.connection = undefined;
        reject(new Error('Realtime connection closed'));
        this.onDisconnected();
      };
    });
    this.connection = { socket, ready };
    return ready;
  }

  stop(): void {
    const connection = this.connection;
    if (!connection) return;
    this.connection = undefined;
    connection.socket.close(1000, 'Client stopped');
  }

  private handleMessage(raw: unknown): void {
    if (typeof raw !== 'string' || raw === 'pong') return;
    let message: { type?: unknown; data?: unknown } | null;
    try {
      message = JSON.parse(raw);
    } catch {
      return;
    }
    if (typeof message?.type === 'string' && message.data && typeof message.data === 'object') {
      this.onEvent(message.type, message.data);
    }
  }
}
