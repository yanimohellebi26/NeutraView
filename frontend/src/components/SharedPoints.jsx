import { Box, Typography } from '@mui/material';

const SIDES = [
  { judgement: 'favorable', title: 'Appréciés par plusieurs avis', color: '#257de0', empty: 'Aucun éloge partagé par au moins deux avis.' },
  { judgement: 'défavorable', title: 'Critiqués par plusieurs avis', color: '#ec4647', empty: 'Aucune critique partagée par au moins deux avis.' },
];

const Quotes = ({ title, quotes }) =>
  quotes.length > 0 && (
    <Box sx={{ mt: 1 }}>
      <Typography variant="caption" color="text.secondary" component="p">
        {title}
      </Typography>
      {quotes.map((quote, index) => (
        <Box key={`${quote.author}-${index}`} component="blockquote" sx={{ m: 0, mt: 0.5 }}>
          <Typography variant="body2">« {quote.sentences.join(' » « ')} »</Typography>
          <Typography variant="caption" color="text.secondary">
            {quote.author}
            {quote.rating !== null && ` · ${quote.rating} / ${quote.rating_scale}`}
          </Typography>
        </Box>
      ))}
    </Box>
  );

const Point = ({ point }) => (
  <Box component="li" sx={{ py: 0.75 }}>
    <Typography variant="body1" component="span" sx={{ fontWeight: 600 }}>
      {point.aspect}
    </Typography>
    <Box component="details" sx={{ '& summary': { cursor: 'pointer' } }}>
      <Typography component="summary" variant="body2" color="text.secondary">
        {point.favorable_count} pour, {point.unfavorable_count} contre · citations
      </Typography>
      <Quotes title="Pour" quotes={point.favorable_quotes} />
      <Quotes title="Contre" quotes={point.unfavorable_quotes} />
    </Box>
  </Box>
);

// Éloges et critiques ont la même place, même quand un côté est vide.
const SharedPoints = ({ points }) => (
  <Box sx={{ mt: 3, display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr' }, gap: 3 }}>
    {SIDES.map((side) => {
      const own = points.filter((point) => point.judgement === side.judgement);
      return (
        <Box key={side.judgement} sx={{ borderTop: `3px solid ${side.color}`, pt: 1 }}>
          <Typography variant="subtitle1" component="h3">
            {side.title}
          </Typography>
          {own.length > 0 ? (
            <Box component="ul" sx={{ listStyle: 'none', p: 0, m: 0 }}>
              {own.map((point) => (
                <Point key={point.aspect} point={point} />
              ))}
            </Box>
          ) : (
            <Typography variant="body2" color="text.secondary">
              {side.empty}
            </Typography>
          )}
        </Box>
      );
    })}
  </Box>
);

export default SharedPoints;
