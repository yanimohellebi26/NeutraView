import React from 'react';
import { Card, CardContent, Typography, Box, Divider } from '@mui/material';

interface StorySummaryProps {
  summary: {
    general_summary: string;
    character_analysis: string;
    impact: string;
    viewing_guide: string;
    additional_info: string;
  };
}

const StorySummary: React.FC<StorySummaryProps> = ({ summary }) => {
  return (
    <Card sx={{ maxWidth: 800, margin: 'auto', mt: 4 }}>
      <CardContent>
        <Typography variant="h5" gutterBottom>
          Résumé de l'histoire
        </Typography>
        
        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Résumé général
          </Typography>
          <Typography variant="body1" paragraph>
            {summary.general_summary}
          </Typography>
        </Box>

        <Divider sx={{ my: 2 }} />

        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Analyse des personnages
          </Typography>
          <Typography variant="body1" paragraph>
            {summary.character_analysis}
          </Typography>
        </Box>

        <Divider sx={{ my: 2 }} />

        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Impact et réception
          </Typography>
          <Typography variant="body1" paragraph>
            {summary.impact}
          </Typography>
        </Box>

        <Divider sx={{ my: 2 }} />

        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Guide de visionnage
          </Typography>
          <Typography variant="body1" paragraph>
            {summary.viewing_guide}
          </Typography>
        </Box>

        <Divider sx={{ my: 2 }} />

        <Box sx={{ mt: 2 }}>
          <Typography variant="h6" gutterBottom>
            Informations complémentaires
          </Typography>
          <Typography variant="body1">
            {summary.additional_info}
          </Typography>
        </Box>
      </CardContent>
    </Card>
  );
};

export default StorySummary; 