import { Box, Tooltip, Typography } from '@mui/material';

// Échelle divergente : deux pôles (bleu / rouge) et un gris neutre au milieu.
const PARTS = [
  { key: 'positif', label: 'Positif', color: '#257de0', ink: '#ffffff' },
  { key: 'neutre', label: 'Neutre', color: '#a3a3a3', ink: '#0b0b0b' },
  { key: 'négatif', label: 'Négatif', color: '#ec4647', ink: '#ffffff' },
];
const MIN_SHARE_FOR_LABEL = 0.12;

const SentimentBar = ({ distribution, total }) => {
  const parts = PARTS.map((part) => {
    const share = distribution?.[part.key] ?? 0;
    return { ...part, share, count: Math.round(share * total) };
  });
  const summary = parts
    .map((p) => `${p.label} : ${Math.round(p.share * 100)} % (${p.count} avis)`)
    .join(', ');

  return (
    <Box>
      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
        Répartition des sentiments sur {total} avis
      </Typography>
      <Box role="img" aria-label={summary} sx={{ display: 'flex', gap: '2px', height: 28 }}>
        {parts
          .filter((p) => p.share > 0)
          .map((p) => (
            <Tooltip key={p.key} title={`${p.label} : ${Math.round(p.share * 100)} % · ${p.count} avis`} arrow>
              <Box
                sx={{
                  flexGrow: p.share,
                  flexBasis: 0,
                  bgcolor: p.color,
                  borderRadius: '4px',
                  display: 'flex',
                  alignItems: 'center',
                  px: 1,
                  minWidth: 0,
                  cursor: 'default',
                }}
              >
                {p.share >= MIN_SHARE_FOR_LABEL && (
                  <Typography variant="caption" sx={{ color: p.ink, fontWeight: 600, whiteSpace: 'nowrap' }}>
                    {Math.round(p.share * 100)} %
                  </Typography>
                )}
              </Box>
            </Tooltip>
          ))}
      </Box>
      <Box component="ul" sx={{ display: 'flex', gap: 2, listStyle: 'none', p: 0, m: 0, mt: 1, flexWrap: 'wrap' }}>
        {parts.map((p) => (
          <Box component="li" key={p.key} sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
            <Box sx={{ width: 10, height: 10, borderRadius: '2px', bgcolor: p.color }} />
            <Typography variant="body2" color="text.secondary">
              {p.label}
              {p.share > 0 && p.share < MIN_SHARE_FOR_LABEL ? ` ${Math.round(p.share * 100)} %` : ''}
            </Typography>
          </Box>
        ))}
      </Box>
    </Box>
  );
};

export default SentimentBar;
