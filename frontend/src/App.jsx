import { useState } from 'react';
import { fetchReviewData } from './api/reviewApi';

function App() {
  const [title, setTitle] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSearch = async () => {
    if (!title.trim()) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const data = await fetchReviewData(title);
      setResult(data);
    } catch (err) {
      setError('Une erreur est survenue lors de la recherche.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container mx-auto p-4">
      <h1 className="text-3xl font-bold mb-6">NeutraView</h1>
      
      <div className="flex gap-2 mb-6">
        <input
          type="text"
          placeholder="Entrez un titre"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="flex-1 p-2 border rounded"
        />
        <button 
          onClick={handleSearch}
          disabled={loading}
          className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 disabled:bg-gray-400"
        >
          {loading ? 'Recherche...' : 'Rechercher'}
        </button>
      </div>

      {error && (
        <div className="text-red-500 mb-4">{error}</div>
      )}

      {result && (
        <div className="space-y-4">
          {result.map((review, index) => (
            <div key={index} className="p-4 border rounded shadow">
              <h2 className="text-xl font-semibold mb-2">{review.title}</h2>
              <p className="mb-2">{review.content}</p>
              <div className="flex justify-between text-sm text-gray-600">
                <span>Source: {review.source}</span>
                <span>Date: {new Date(review.date).toLocaleDateString()}</span>
              </div>
              <div className="mt-2 flex justify-between text-sm">
                <span className={`px-2 py-1 rounded ${
                  review.sentiment === 'positif' ? 'bg-green-100 text-green-800' :
                  review.sentiment === 'négatif' ? 'bg-red-100 text-red-800' :
                  'bg-gray-100 text-gray-800'
                }`}>
                  Sentiment: {review.sentiment}
                </span>
                <span className="text-blue-600">
                  Confiance: {(review.confidence * 100).toFixed(1)}%
                </span>
              </div>
              <a 
                href={review.url} 
                target="_blank" 
                rel="noopener noreferrer"
                className="mt-2 text-sm text-blue-500 hover:underline"
              >
                Voir l'avis complet
              </a>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default App;
