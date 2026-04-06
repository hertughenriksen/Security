import Terminal from '@/components/Terminal';
import Link from 'next/link';

export default async function Home() {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000';
  let stats = {
    total_repos_scanned: 0,
    total_vulnerabilities_found: 0,
    vulnerabilities_fixed: 0,
    total_cost_usd: 0
  };
  let models = [];

  try {
    const [statsRes, modelsRes] = await Promise.all([
      fetch(`${apiUrl}/api/stats`, { cache: 'no-store' }),
      fetch(`${apiUrl}/api/models`, { cache: 'no-store' })
    ]);
    if (statsRes.ok) stats = await statsRes.json();
    if (modelsRes.ok) models = await modelsRes.json();
  } catch (e) {
    console.error("Failed to fetch stats", e);
  }

  return (
    <main className="min-h-screen bg-black text-white p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        <header className="flex justify-between items-center pb-8 border-b border-gray-800">
          <div>
            <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-500 to-purple-500 bg-clip-text text-transparent">
              AI Security Swarm
            </h1>
            <p className="text-gray-400 mt-2">Autonomous Multi-Agent Repository Scanner</p>
          </div>
          <nav className="space-x-4">
            <Link href="/repositories" className="text-gray-300 hover:text-white px-4 py-2 rounded-lg hover:bg-gray-800 transition">Repositories</Link>
            <Link href="/admin" className="text-gray-300 hover:text-white px-4 py-2 rounded-lg hover:bg-gray-800 transition">Admin Settings</Link>
          </nav>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-gray-900 p-6 rounded-xl border border-gray-800">
            <h3 className="text-gray-400 text-sm font-medium">Repositories Scanned</h3>
            <p className="text-3xl font-bold mt-2">{stats.total_repos_scanned}</p>
          </div>
          <div className="bg-gray-900 p-6 rounded-xl border border-gray-800">
            <h3 className="text-gray-400 text-sm font-medium">Vulnerabilities Found</h3>
            <p className="text-3xl font-bold mt-2 text-yellow-500">{stats.total_vulnerabilities_found}</p>
          </div>
          <div className="bg-gray-900 p-6 rounded-xl border border-gray-800">
            <h3 className="text-gray-400 text-sm font-medium">Vulnerabilities Fixed</h3>
            <p className="text-3xl font-bold mt-2 text-green-500">{stats.vulnerabilities_fixed}</p>
          </div>
          <div className="bg-gray-900 p-6 rounded-xl border border-gray-800">
            <h3 className="text-gray-400 text-sm font-medium">Total AI Cost</h3>
            <p className="text-3xl font-bold mt-2 text-purple-400">${stats.total_cost_usd.toFixed(2)}</p>
          </div>
        </div>

        <div className="space-y-4">
          <h2 className="text-2xl font-semibold">Live Agent Terminals</h2>
          <Terminal />
        </div>

        <div className="space-y-4">
          <h2 className="text-2xl font-semibold">Model Usage Stats</h2>
          <div className="bg-gray-900 rounded-xl border border-gray-800 overflow-hidden">
            <table className="w-full text-left">
              <thead className="bg-gray-800">
                <tr>
                  <th className="p-4 font-medium text-gray-300">Model Name</th>
                  <th className="p-4 font-medium text-gray-300">Requests</th>
                  <th className="p-4 font-medium text-gray-300">Tokens Used</th>
                  <th className="p-4 font-medium text-gray-300">Total Cost</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                {models.map((m: any) => (
                  <tr key={m.model}>
                    <td className="p-4 font-mono text-sm text-blue-400">{m.model}</td>
                    <td className="p-4 text-gray-300">{m.requests}</td>
                    <td className="p-4 text-gray-300">{m.tokens.toLocaleString()}</td>
                    <td className="p-4 text-yellow-500">${m.cost.toFixed(4)}</td>
                  </tr>
                ))}
                {models.length === 0 && (
                  <tr><td colSpan={4} className="p-4 text-center text-gray-500">No data available yet</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

      </div>
    </main>
  );
}
