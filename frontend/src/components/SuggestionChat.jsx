import React, { useState } from 'react';
import { 
  Box, 
  Paper, 
  TextField, 
  Button, 
  Typography, 
  List, 
  ListItem, 
  ListItemText,
  Divider,
  Chip
} from '@mui/material';
import SendIcon from '@mui/icons-material/Send';

const SuggestionChat = ({ onSendMessage }) => {
  const [message, setMessage] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!message.trim()) return;

    const userMessage = { type: 'user', content: message };
    setChatHistory(prev => [...prev, userMessage]);
    setMessage('');
    setLoading(true);

    try {
      const response = await onSendMessage(message);
      const botMessage = { type: 'bot', content: response };
      setChatHistory(prev => [...prev, botMessage]);
    } catch (error) {
      console.error('Erreur lors de l\'envoi du message:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Paper 
        elevation={3} 
        sx={{ 
          p: 2, 
          mb: 2, 
          flexGrow: 1, 
          overflow: 'auto',
          backgroundColor: 'background.paper'
        }}
      >
        <List>
          {chatHistory.map((msg, index) => (
            <React.Fragment key={index}>
              <ListItem
                sx={{
                  flexDirection: 'column',
                  alignItems: msg.type === 'user' ? 'flex-end' : 'flex-start',
                }}
              >
                <Box
                  sx={{
                    maxWidth: '70%',
                    backgroundColor: msg.type === 'user' ? 'primary.main' : 'grey.100',
                    color: msg.type === 'user' ? 'white' : 'text.primary',
                    p: 2,
                    borderRadius: 2,
                  }}
                >
                  {msg.type === 'bot' && msg.content.recommendations ? (
                    <>
                      <Typography variant="body1" gutterBottom>
                        {msg.content.analysis}
                      </Typography>
                      <Divider sx={{ my: 2 }} />
                      {msg.content.recommendations.map((rec, i) => (
                        <Box key={i} sx={{ mb: 2 }}>
                          <Typography variant="subtitle1">
                            {rec.title} {rec.year && `(${rec.year})`}
                          </Typography>
                          {rec.format && (
                            <Chip
                              label={rec.format}
                              size="small"
                              sx={{ mr: 1, mb: 1 }}
                            />
                          )}
                          {rec.platforms && (
                            <Chip
                              label={rec.platforms}
                              variant="outlined"
                              size="small"
                              sx={{ mb: 1 }}
                            />
                          )}
                          <Typography variant="body2">
                            {rec.description}
                          </Typography>
                        </Box>
                      ))}
                      <Divider sx={{ my: 2 }} />
                      <Typography variant="body2">
                        {msg.content.justification}
                      </Typography>
                    </>
                  ) : (
                    <Typography variant="body1">
                      {msg.content}
                    </Typography>
                  )}
                </Box>
              </ListItem>
              {index < chatHistory.length - 1 && <Divider />}
            </React.Fragment>
          ))}
        </List>
      </Paper>

      <Paper 
        component="form" 
        onSubmit={handleSubmit}
        sx={{ 
          p: 2, 
          display: 'flex', 
          gap: 2,
          backgroundColor: 'background.paper'
        }}
      >
        <TextField
          fullWidth
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Décrivez le type de film ou série que vous recherchez..."
          disabled={loading}
        />
        <Button
          type="submit"
          variant="contained"
          disabled={loading || !message.trim()}
          endIcon={<SendIcon />}
        >
          {loading ? 'Envoi...' : 'Envoyer'}
        </Button>
      </Paper>
    </Box>
  );
};

export default SuggestionChat;
