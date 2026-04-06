import Link from 'next/link';

export default async function Repositories() {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://backend:8000';
  let repos = [];

  try {
    const res = await fetch(`${apiUrl}/api/repositories?limit=100`, { cache: 'no-store' });
    if (res.ok) repos = await res.json();
  } catch (e) {
    console.error("Failed to fetch repositories", e);
  }

  return (
    <main className="min-h-screen bg-black text-white p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        <header className="flex justify-between items-center pb-8 border-b border-gray-800">
          <div>
            <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-500 to-purple-500 bg-clip-text text-transparent">
              Scanned Repositories
            </h1>
            <p className="text-gray-400 mt-2">Database of codebases analyzed by the swarm</p>
          </div>
          <nav className="space-x-4">
            <Link href="/" className="text-gray-300 hover:text-white px-4 py-2 rounded-lg hover:bg-gray-800 transition">Dashboard</Link>
          </nav>
        </header>

        <div className="bg-gray-900 rounded-xl border border-gray-800 overflow-hidden">
          <table className="w-full text-left">
            <thead className="bg-gray-800">
              <tr>
                <th className="p-4 font-medium text-gray-300">Repository</th>
                <th className="p-4 font-medium text-gray-300">Stars</th>
                <th className="p-4 font-medium text-gray-300">Code Quality</th>
                <th className="p-4 font-medium text-gray-300">Themes / Tags</th>
                <th className="p-4 font-medium text-gray-300">Last Scanned</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {repos.map((repo: any) => (
                <tr key={repo.id} className="hover:bg-gray-800/50 transition">
                  <td className="p-4 font-medium text-blue-400">
                    <a href={`https://github.com/${repo.full_name}`} target="_blank" rel="noreferrer">
                      {repo.full_name}
                    </a>
                  </td>
                  <td className="p-4 text-gray-300 flex items-center gap-1">
                    <svg className="w-4 h-4 text-yellow-500" fill="currentColor" viewBox="0 0 20 20"><path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" /></svg>
                    {repo.stars.toLocaleString()}
                  </td>
                  <td className="p-4">
                    {repo.code_quality_percent !== null ? (
                      <div className="flex items-center gap-2">
                        <div className="w-full bg-gray-700 rounded-full h-2.5 max-w-[100px]">
                          <div className={`h-2.5 rounded-full ${repo.code_quality_percent > 80 ? 'bg-green-500' : repo.code_quality_percent > 50 ? 'bg-yellow-500' : 'bg-red-500'}`} style={{ width: `${repo.code_quality_percent}%` }}></div>
                        </div>
                        <span className="text-sm text-gray-300">{repo.code_quality_percent}%</span>
                      </div>
                    ) : <span className="text-gray-500 text-sm">N/A</span>}
                  </td>
                  <td className="p-4">
                    <div className="flex flex-wrap gap-2">
                      {repo.themes && repo.themes.slice(0, 3).map((theme: string) => (
                        <span key={theme} className="px-2 py-1 bg-gray-800 text-xs rounded-md text-gray-400 border border-gray-700">
                          {theme}
                        </span>
                      ))}
                      {repo.themes && repo.themes.length > 3 && (
                        <span className="text-gray-500 text-xs">+{repo.themes.length - 3}</span>
                      )}
                    </div>
                  </td>
                  <td className="p-4 text-sm text-gray-400">
                    {repo.last_scanned_at ? new Date(repo.last_scanned_at).toLocaleString() : new Date(repo.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
              {repos.length === 0 && (
                <tr><td colSpan={5} className="p-8 text-center text-gray-500">No repositories scanned yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </main>
  );
}
