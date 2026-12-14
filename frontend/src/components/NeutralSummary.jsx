import { Card, CardContent, Typography, Box, Chip, List, ListItem } from '@mui/material';
import SentimentBar from './SentimentBar';

const NeutralSummary = ({ summary, total }) => {
  const [headline] = summary.summary.split('\n');
  const sentences = summary.key_points?.relevant_sentences?.slice(0, 5) || [];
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

        {sentences.length > 0 && (
          <Box sx={{ mt: 3 }}>
            <Typography variant="subtitle1" component="h3">
              Points mentionnés par plusieurs avis
            </Typography>
            <List dense sx={{ listStyleType: 'disc', pl: 3 }}>
              {sentences.map((sentence) => (
                <ListItem key={sentence} sx={{ display: 'list-item', py: 0.25 }}>
                  {sentence}
                </ListItem>
              ))}
            </List>
          </Box>
        )}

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
