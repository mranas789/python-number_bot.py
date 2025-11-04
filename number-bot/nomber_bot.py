import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
import requests
import qrcode
import io
import json

# Bot Configuration - APNA BOT TOKEN YAHAN DALEN
BOT_TOKEN = "8532414167:AAEK8ZReybVxMDG4zR5pPT8cgMiBkCDgGco"  # Yahan apna bot token dalo
API_URL = "http://46.202.179.237:8080/num={}"

# User credits storage
user_credits = {}

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    user_id = update.effective_user.id
    
    # New users ko 3 free credits den
    if user_id not in user_credits:
        user_credits[user_id] = {
            'credits': 3,
            'free_used': False
        }
    
    keyboard = [
        [InlineKeyboardButton("🔍 Number Search", callback_data="search")],
        [InlineKeyboardButton("💰 My Credits", callback_data="credits")],
        [InlineKeyboardButton("📱 Generate QR", callback_data="qr")],
        [InlineKeyboardButton("ℹ️ Help", callback_data="help")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "Welcome to Number Information Bot!\n\n"
        "✨ You get 3 FREE credits\n"
        "🔍 Each number search costs 10₹ after free credits\n\n"
        "Choose an option:",
        reply_markup=reply_markup
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button clicks"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    data = query.data
    
    if data == "search":
        await query.edit_message_text(
            "Please send the phone number you want to search:\n"
            "Format: +919876543210 or 9876543210"
        )
        context.user_data['awaiting_number'] = True
        
    elif data == "credits":
        credits_info = user_credits.get(user_id, {'credits': 0, 'free_used': False})
        await query.edit_message_text(
            f"💰 Your Credits: {credits_info['credits']}\n"
            f"🎁 Free Credits Used: {'Yes' if credits_info['free_used'] else 'No'}"
        )
        
    elif data == "qr":
        await query.edit_message_text(
            "Send the text/URL you want to convert to QR code:"
        )
        context.user_data['awaiting_qr'] = True
        
    elif data == "help":
        await query.edit_message_text(
            "🤖 Bot Help:\n\n"
            "🔍 Number Search: Get information about any phone number\n"
            "💰 Credits: Check your available credits\n"
            "📱 QR Generator: Create QR codes from text/URLs\n\n"
            "🎁 You get 3 FREE searches!\n"
            "💵 After that, each search costs 10₹"
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle user messages"""
    user_id = update.effective_user.id
    message_text = update.message.text
    
    # Initialize user credits if not exists
    if user_id not in user_credits:
        user_credits[user_id] = {
            'credits': 3,
            'free_used': False
        }
    
    # Handle number search
    if context.user_data.get('awaiting_number'):
        context.user_data['awaiting_number'] = False
        
        # Check credits
        if user_credits[user_id]['credits'] <= 0:
            await update.message.reply_text(
                "❌ Insufficient credits!\n"
                "Please purchase more credits to continue searching."
            )
            return
        
        # Process number
        phone_number = message_text.strip()
        await process_number_search(update, context, phone_number, user_id)
        
    # Handle QR generation
    elif context.user_data.get('awaiting_qr'):
        context.user_data['awaiting_qr'] = False
        await generate_qr_code(update, message_text)
        
    else:
        await update.message.reply_text("Please use the menu buttons to interact with the bot.")

async def process_number_search(update: Update, context: ContextTypes.DEFAULT_TYPE, phone_number: str, user_id: int):
    """Process number search request"""
    try:
        # Validate phone number
        if not phone_number.replace('+', '').isdigit():
            await update.message.reply_text("❌ Please enter a valid phone number!")
            return
        
        # Show searching message
        search_msg = await update.message.reply_text("🔍 Searching... Please wait!")
        
        # API call
        api_response = requests.get(API_URL.format(phone_number))
        
        if api_response.status_code == 200:
            # Deduct credit
            user_credits[user_id]['credits'] -= 1
            if not user_credits[user_id]['free_used'] and user_credits[user_id]['credits'] < 3:
                user_credits[user_id]['free_used'] = True
            
            # Format response
            try:
                data = api_response.json()
                response_text = format_number_info(data)
            except:
                response_text = api_response.text
            
            await search_msg.edit_text(
                f"✅ Search Complete!\n\n"
                f"{response_text}\n\n"
                f"Remaining Credits: {user_credits[user_id]['credits']}"
            )
            
        else:
            await search_msg.edit_text("❌ Error fetching number information. Please try again.")
            
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

def format_number_info(data):
    """Format the number information response"""
    if isinstance(data, dict):
        formatted = ""
        for key, value in data.items():
            formatted += f"**{key}**: {value}\n"
        return formatted
    else:
        return str(data)

async def generate_qr_code(update: Update, text: str):
    """Generate QR code from text"""
    try:
        # Create QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(text)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to bytes
        bio = io.BytesIO()
        img.save(bio, 'PNG')
        bio.seek(0)
        
        # Send image
        await update.message.reply_photo(
            photo=bio,
            caption=f"📱 QR Code for: {text[:50]}..."
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error generating QR code: {str(e)}")

async def credits_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check credits via command"""
    user_id = update.effective_user.id
    credits_info = user_credits.get(user_id, {'credits': 0, 'free_used': False})
    
    await update.message.reply_text(
        f"💰 Your Credits: {credits_info['credits']}\n"
        f"🎁 Free Credits: {'Used' if credits_info['free_used'] else 'Available'}"
    )

def main():
    """Start the bot"""
    # Create Application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("credits", credits_command))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Start bot
    print("Bot is running...")
    application.run_polling()

if __name__ == '__main__':
    main()