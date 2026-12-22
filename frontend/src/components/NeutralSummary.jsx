import { Card, CardContent, Typography, Box, Chip } from '@mui/material';
import SentimentBar from './SentimentBar';
import SharedPoints from './SharedPoints';

const NeutralSummary = ({ summary, total }) => {
  const [headline] = summary.summary.split('\n');
  const points = summary.key_points?.shared_points || [];
  const keywords = summary.key_points?.top_words?.slice(0, 10) || [];

  return (
    <Card variant="outlined" sx={{ mb: 3 }}>
      <CardContent>
        <Typography variant="h5" component="h2" gutterBottom>
          Résumé neutre
        </Typography>
        <Typography variant="body1" sx={{ mb: 2 }}>
          {headline}
        </Typography>

        <SentimentBar distribution={summary.sentiment_distribution} total={total} />

        {total > 0 && <SharedPoints points={points} />}

        {keywords.length > 0 && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="subtitle1" component="h3" gutterBottom>
              Mots-clés récurrents
            </Typography>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
              {keywords.map((word) => (
                <Chip key={word} label={word} size="small" variant="outlined" />
              ))}
            </Box>
          </Box>
        )}
      </CardContent>
    </Card>
  );
};

export default NeutralSummary;
