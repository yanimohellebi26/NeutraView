import { Fragment, useState } from 'react';
import { Box, Paper, TextField, Button, Typography, List, ListItem, Divider, Chip } from '@mui/material';
import SendIcon from '@mui/icons-material/Send';

function BotAnswer({ content }) {
  if (typeof content === 'string') {
    return <Typography variant="body1">{content}</Typography>;
  }
  const modeLabel = content.mode === 'llm' ? `LLM : ${content.model}` : 'Démo : mots-clés, sans LLM';
  return (
    <>
      <Chip label={modeLabel} size="small" variant="outlined" sx={{ mb: 1 }} />
      {content.analysis && (
        <Typography variant="body1" gutterBottom>
          {content.analysis}
        </Typography>
      )}
      <Divider sx={{ my: 2 }} />
      {(content.recommendations || []).map((rec) => (
        <Box key={`${rec.title}-${rec.year}`} sx={{ mb: 2 }}>
          <Typography variant="subtitle1">
            {rec.title} {rec.year && `(${rec.year})`}
          </Typography>
          {rec.format && <Chip label={rec.format} size="small" sx={{ mr: 1, mb: 1 }} />}
          {rec.platforms && <Chip label={rec.platforms} variant="outlined" size="small" sx={{ mb: 1 }} />}
          <Typography variant="body2">{rec.description}</Typography>
        </Box>
      ))}
      {content.justification && (
        <>
          <Divider sx={{ my: 2 }} />
          <Typography variant="body2">{content.justification}</Typography>
        </>
      )}
    </>
  );
}

const SuggestionChat = ({ onSendMessage }) => {
  const [message, setMessage] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const prompt = message.trim();
    if (!prompt) return;

    setChatHistory((prev) => [...prev, { type: 'user', content: prompt }]);
    setMessage('');
    setLoading(true);

    try {
      const response = await onSendMessage(prompt);
      setChatHistory((prev) => [...prev, { type: 'bot', content: response }]);
    } catch (error) {
      setChatHistory((prev) => [...prev, { type: 'bot', content: `Erreur : ${error.message}` }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Paper variant="outlined" sx={{ p: 2, mb: 2, flexGrow: 1, overflow: 'auto' }}>
        {chatHistory.length === 0 && (
          <Typography color="text.secondary">
            Décrivez une envie (« un thriller sur les rêves », « une comédie sur une famille »…) et NeutraView
            propose des œuvres.
          </Typography>
        )}
        <List>
          {chatHistory.map((msg, index) => (
            <Fragment key={index}>
              <ListItem sx={{ flexDirection: 'column', alignItems: msg.type === 'user' ? 'flex-end' : 'flex-start' }}>
                <Box
                  sx={{
                    maxWidth: '80%',
                    bgcolor: msg.type === 'user' ? 'primary.main' : 'grey.100',
                    color: msg.type === 'user' ? 'primary.contrastText' : 'text.primary',
                    p: 2,
                    borderRadius: 2,
                  }}
                >
                  {msg.type === 'bot' ? <BotAnswer content={msg.content} /> : <Typography>{msg.content}</Typography>}
                </Box>
              </ListItem>
              {index < chatHistory.length - 1 && <Divider />}
            </Fragment>
          ))}
        </List>
      </Paper>

      <Paper component="form" variant="outlined" onSubmit={handleSubmit} sx={{ p: 2, display: 'flex', gap: 2 }}>
        <TextField
          fullWidth
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Décrivez le type de film ou de série que vous recherchez…"
          disabled={loading}
        />
        <Button type="submit" variant="contained" disabled={loading || !message.trim()} endIcon={<SendIcon />}>
          {loading ? 'Envoi…' : 'Envoyer'}
        </Button>
      </Paper>
    </Box>
  );
};

export default SuggestionChat;
