"use client";
import { useEffect, useState, useRef } from 'react';

type LogEntry = {
  bot_id: string;
  timestamp: string;
  action: string;
  details: string;
  model: string;
  cost: number;
};

export default function Terminal() {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Determine WS URL based on current window location
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = process.env.NEXT_PUBLIC_API_URL
      ? process.env.NEXT_PUBLIC_API_URL.replace('http', 'ws') + '/ws/terminal'
      : `${protocol}//${window.location.hostname}:8000/ws/terminal`;

    const ws = new WebSocket(wsUrl);

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setLogs((prev) => [...prev.slice(-100), data]); // Keep last 100
      } catch (e) {
        console.error(e);
      }
    };

    return () => ws.close();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  // Group logs by Bot ID to show multiple "terminals"
  const botIds = Array.from(new Set(logs.map(l => l.bot_id))).filter(Boolean);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 h-[600px]">
      {botIds.length === 0 && (
        <div className="col-span-full h-full flex items-center justify-center bg-gray-900 rounded-lg text-gray-500 font-mono">
          Waiting for agents to start...
        </div>
      )}
      {botIds.map(botId => (
        <div key={botId} className="bg-gray-900 rounded-lg p-4 font-mono text-sm overflow-y-auto flex flex-col shadow-xl border border-gray-800">
          <div className="text-green-500 mb-2 font-bold border-b border-gray-800 pb-2 flex justify-between">
            <span>{botId} [ACTIVE]</span>
            <span className="text-xs text-gray-500 flex gap-2">
                <span>Total 24h: {logs.filter(l => l.bot_id === botId && l.action === 'FOUND').length} issues</span>
            </span>
          </div>
          <div className="flex-1 overflow-y-auto space-y-1">
            {logs.filter(l => l.bot_id === botId).map((log, i) => (
              <div key={i} className="text-gray-300">
                <span className="text-gray-600">[{new Date(log.timestamp).toLocaleTimeString()}]</span>{' '}
                <span className={`font-bold ${
                  log.action === 'ERROR' ? 'text-red-500' :
                  log.action === 'SUCCESS' ? 'text-green-500' :
                  log.action === 'FOUND' ? 'text-yellow-500' : 'text-blue-400'
                }`}>[{log.action}]</span>{' '}
                {log.details}
                {log.model && <span className="text-purple-400 ml-2">[{log.model}]</span>}
                {log.cost > 0 && <span className="text-yellow-600 ml-2">[${log.cost.toFixed(4)}]</span>}
              </div>
            ))}
            <div ref={bottomRef} />
          </div>
        </div>
      ))}
    </div>
  );
}
