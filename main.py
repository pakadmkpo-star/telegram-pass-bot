import asyncio
import re
import logging
from telethon import TelegramClient, events
from telethon.tl.types import User
from config import Config

class PassAutomationBot:
    """Telegram bot for automating pass orders."""
    
    def __init__(self):
        self.config = Config()
        self.logger = self.config.setup_logging()
        
        # Initialize client
        self.client = None
        
        # Bot username for pass ordering
        self.pass_bot_username = self.config.pass_bot_username
        
        self.logger.info("Pass Automation Bot initialized")
    
    async def start_client(self):
        """Start the Telegram client."""
        try:
            self.client = TelegramClient(
                self.config.session,
                self.config.api_id,
                self.config.api_hash
            )
            
            await self.client.start(phone=self.config.phone)
            self.logger.info("Client started successfully")
            
            # Get bot information for mention detection
            me = await self.client.get_me()
            self.bot_username = me.username
            self.bot_id = me.id
            
            self.logger.info(f"Bot username: @{self.bot_username}, ID: {self.bot_id}")
            
            # Test connection to the pass bot
            try:
                bot_entity = await self.client.get_entity(self.pass_bot_username)
                self.logger.info(f"Connected to pass bot: @{self.pass_bot_username}")
                return True
            except Exception as e:
                self.logger.error(f"Failed to connect to pass bot: {e}")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to start client: {e}")
            return False
    
    def extract_fio_from_message(self, message_text):
        """Extract ФИО (full name) from message text."""
        # Remove bot mention from message
        clean_text = re.sub(rf'@{self.bot_username}', '', message_text, flags=re.IGNORECASE)
        clean_text = clean_text.strip()
        
        # Simple pattern to match Russian names (2-3 words, Cyrillic characters)
        # This pattern looks for 2-3 words with Cyrillic characters
        fio_pattern = r'[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?'
        
        match = re.search(fio_pattern, clean_text)
        if match:
            fio = match.group().strip()
            self.logger.info(f"Extracted ФИО: {fio}")
            return fio
        
        # If no pattern match, try to extract any meaningful text
        words = clean_text.split()
        if len(words) >= 2:
            # Take first 2-3 words as potential ФИО
            potential_fio = ' '.join(words[:3])
            self.logger.info(f"Using potential ФИО: {potential_fio}")
            return potential_fio
        
        return None
    
    async def send_pass_request(self, fio):
        """Send pass request to the pass bot."""
        try:
            # Format the message for the pass bot
            # Assuming the bot expects a command like /register or similar
            message = f"/register {fio}"
            
            await self.client.send_message(self.pass_bot_username, message)
            self.logger.info(f"Sent pass request for {fio} to @{self.pass_bot_username}")
            
            # Wait a moment for bot response
            await asyncio.sleep(2)
            
            # Try to get the last message from the bot to confirm
            try:
                messages = await self.client.get_messages(self.pass_bot_username, limit=1)
                if messages:
                    bot_response = messages[0].text
                    self.logger.info(f"Bot response: {bot_response}")
                    return True, bot_response
            except Exception as e:
                self.logger.warning(f"Could not get bot response: {e}")
            
            return True, "Request sent successfully"
            
        except Exception as e:
            self.logger.error(f"Failed to send pass request: {e}")
            return False, str(e)
    
    async def send_confirmation_to_monitor(self, fio, success, response_message):
        """Send confirmation message back to monitoring chat."""
        try:
            if success:
                message = f"✅ Пропуск заказан для: {fio}\nОтвет бота: {response_message}"
            else:
                message = f"❌ Ошибка при заказе пропуска для: {fio}\nОшибка: {response_message}"
            
            await self.client.send_message(self.config.monitor_chat_id, message)
            self.logger.info(f"Sent confirmation to monitor chat: {success}")
            
        except Exception as e:
            self.logger.error(f"Failed to send confirmation: {e}")
    
    async def handle_mention(self, event):
        """Handle message that mentions the bot."""
        try:
            message = event.message
            message_text = message.text or ""
            
            self.logger.info(f"Received mention: {message_text}")
            
            # Extract ФИО from the message
            fio = self.extract_fio_from_message(message_text)
            
            if not fio:
                await self.client.send_message(
                    self.config.monitor_chat_id,
                    "❌ Не удалось извлечь ФИО из сообщения. Пожалуйста, укажите ФИО в формате: Имя Фамилия"
                )
                return
            
            # Send pass request
            success, response = await self.send_pass_request(fio)
            
            # Send confirmation back to monitoring chat
            await self.send_confirmation_to_monitor(fio, success, response)
            
        except Exception as e:
            self.logger.error(f"Error handling mention: {e}")
            try:
                await self.client.send_message(
                    self.config.monitor_chat_id,
                    f"❌ Произошла ошибка при обработке запроса: {str(e)}"
                )
            except:
                pass
    
    async def start_monitoring(self):
        """Start monitoring for mentions."""
        try:
            # Register event handler for mentions
            @self.client.on(events.NewMessage(chats=self.config.monitor_chat_id))
            async def mention_handler(event):
                message = event.message
                # Check if message mentions the bot
                if (message.mentioned or 
                    (message.text and f"@{self.bot_username}" in message.text.lower())):
                    await self.handle_mention(event)
            
            self.logger.info(f"Started monitoring chat {self.config.monitor_chat_id} for mentions")
            
            # Send startup message
            await self.client.send_message(
                self.config.monitor_chat_id,
                "🤖 Бот для автоматизации заказа пропусков запущен и готов к работе!"
            )
            
            # Keep the client running
            await self.client.run_until_disconnected()
            
        except Exception as e:
            self.logger.error(f"Error in monitoring: {e}")
            raise
    
    async def start(self):
        """Start the bot."""
        try:
            self.logger.info("Starting Pass Automation Bot...")
            
            # Start client
            client_success = await self.start_client()
            
            if not client_success:
                self.logger.error("Failed to start client")
                return False
            
            # Start monitoring
            await self.start_monitoring()
            
        except Exception as e:
            self.logger.error(f"Failed to start bot: {e}")
            return False
    
    async def stop(self):
        """Stop the bot and disconnect client."""
        try:
            if self.client:
                await self.client.disconnect()
                self.logger.info("Client disconnected")
                
        except Exception as e:
            self.logger.error(f"Error stopping bot: {e}")

async def main():
    """Main function."""
    bot = PassAutomationBot()
    
    try:
        await bot.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        await bot.stop()

if __name__ == "__main__":
    asyncio.run(main())
