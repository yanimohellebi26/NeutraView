import { Card, CardContent, Typography, Box, Divider, Chip } from '@mui/material';

const SECTIONS = [
  ['general_summary', 'Résumé général'],
  ['character_analysis', 'Personnages'],
  ['impact', 'Impact et réception'],
  ['viewing_guide', 'Guide de visionnage'],
  ['additional_info', 'Informations complémentaires'],
];

const StorySummary = ({ summary }) => {
  const sections = SECTIONS.filter(([key]) => summary[key]);
  const modeLabel = summary.mode === 'llm' ? `Généré par ${summary.model}` : 'Fiche de démo (sans LLM)';

  return (
    <Card variant="outlined">
      <CardContent>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
          <Typography variant="h5" component="h2">
            L'histoire, sans spoiler
          </Typography>
          <Chip label={modeLabel} size="small" variant="outlined" />
        </Box>

        {sections.map(([key, title], index) => (
          <Box key={key} sx={{ mt: 2 }}>
            {index > 0 && <Divider sx={{ mb: 2 }} />}
            <Typography variant="h6" component="h3" gutterBottom>
              {title}
            </Typography>
            <Typography variant="body1" sx={{ whiteSpace: 'pre-line' }}>
              {summary[key]}
            </Typography>
          </Box>
        ))}
      </CardContent>
    </Card>
  );
};

export default StorySummary;
