export interface CommandResult {
  deviceId: string;
  commandId: string;
  command: string;
  status: string;
  reason?: string;
}

export interface CommandRequest {
  deviceId: string;
  command: string;
  commandId?: string;
}

const TERMINAL = new Set(['ACKNOWLEDGED', 'APPLIED', 'REJECTED', 'FAILED', 'TIMEOUT']);

export class PendingCommands {
  private readonly requests = new Map<string, CommandRequest>();
  private readonly early = new Map<string, CommandResult>();

  waiting(deviceId: string): boolean {
    return this.requests.has(deviceId);
  }

  track(deviceId: string, command: string): CommandRequest | undefined {
    if (this.waiting(deviceId)) return;
    const request = { deviceId, command };
    this.requests.set(deviceId, request);
    return request;
  }

  accept(request: CommandRequest, commandId: string): CommandResult | undefined {
    if (!this.isCurrent(request) || !commandId) return;
    request.commandId = commandId;
    const early = this.early.get(commandId);
    this.early.delete(commandId);
    return early ? this.receive(early) : undefined;
  }

  receive(result: CommandResult): CommandResult | undefined {
    const request = this.requests.get(result.deviceId);
    if (!request || !result.commandId || request.command !== result.command || !TERMINAL.has(result.status))
      return;
    if (!request.commandId) {
      this.early.set(result.commandId, result);
      if (this.early.size > 32) this.early.delete(this.early.keys().next().value!);
      return;
    }
    if (request.commandId !== result.commandId) return;
    this.requests.delete(request.deviceId);
    return result;
  }

  isCurrent(request: CommandRequest): boolean {
    return this.requests.get(request.deviceId) === request;
  }

  forget(request: CommandRequest): boolean {
    if (!this.isCurrent(request)) return false;
    this.requests.delete(request.deviceId);
    return true;
  }

  active(): readonly CommandRequest[] {
    return [...this.requests.values()];
  }
}
