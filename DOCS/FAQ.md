# ❓ HamzAI Gold Tier - Frequently Asked Questions

## 🚀 Getting Started

### Q: What's the minimum system requirement?
**A:**
- **CPU**: 4 cores (8+ recommended for high volume)
- **RAM**: 8GB (16GB recommended)
- **Storage**: 10GB SSD (50GB+ recommended for long-term logs)
- **OS**: Windows 10 Pro, Ubuntu 22.04+, or macOS 12+

### Q: Can I run HamzAI on a VPS?
**A:** Yes, but ensure:
- Minimum 2GB RAM per platform you activate
- SSD storage for database performance
- Stable internet connection for browser automation
- Sufficient bandwidth for media uploads

## 🔧 Technical Issues

### Q: "Playwright browser not launching" error
**A:** Solutions:
1. Run `playwright install` to download browsers
2. Install system dependencies:
   ```bash
   # Ubuntu/Debian
   sudo apt-get install libnss3 libatk1.0-0 libdrm2 libxcomposite1 libxdamage1 libxrandr2 libgbm1 libxss1 libasound2

   # Windows
   # Ensure Windows is updated
   # Run as Administrator if needed
   ```
3. Check if antivirus is blocking browser execution

### Q: "Session expired" errors on platforms
**A:**
- Sessions typically last 30-90 days depending on platform
- Use `python hamzai.py login [platform]` to re-authenticate
- Enable "Remember me" during login when possible
- Consider using platform-specific API keys where available

### Q: High CPU/Memory usage
**A:** Optimization tips:
- Reduce browser instances: Set `MAX_PARALLEL_BROWSERS=2` in config
- Increase polling intervals for less critical platforms
- Use `--headless` mode for production (already default)
- Archive old logs regularly

## 📱 Platform-Specific Issues

### Gmail
**Q: "Rate limit exceeded" errors**
**A:**
- Gmail API has 250 quota units per user per second
- Implement exponential backoff in custom scripts
- Use batch operations when possible
- Consider Gmail's daily sending limits (500 for trial accounts)

### LinkedIn
**Q: "Action blocked" or "Commercial use limit"**
**A:**
- LinkedIn has strict automation policies
- Use premium accounts for higher limits
- Space out connection requests (max 100/week recommended)
- Vary message templates to avoid spam detection

### Facebook
**Q: "Session invalidated" frequently**
**A:**
- Facebook is aggressive about bot detection
- Use consistent IP addresses
- Avoid rapid-fire actions
- Enable 2FA for better session stability

### X/Twitter
**Q: "Rate limit exceeded"**
**A:**
- X API v2 has tiered rate limits
- Essential: 500K tweets/month
- Elevated: 2M tweets/month
- Academic/Enterprise: Higher limits available

### WhatsApp
**Q: QR code keeps expiring**
**A:**
- Ensure phone has stable internet
- Don't use WhatsApp Web elsewhere during setup
- Keep phone unlocked during QR scan
- Re-scan within 2 minutes of generation

### Odoo
**Q: "Access denied" API errors**
**A:**
- Verify API key has correct permissions
- Check database name in connection string
- Ensure Odoo is accessible from HamzAI server
- Review Odoo server logs for detailed errors

## 🛡️ Security & Privacy

### Q: Is my data secure?
**A:** Security measures include:
- All credentials stored locally (never cloud)
- OAuth tokens encrypted at rest
- No data transmission to third parties
- Open-source code for transparency
- Human-in-the-Loop approval for all actions

### Q: Can HamzAI access my personal accounts?
**A:**
- Only accounts you explicitly connect
- Separate business and personal vault sections
- Granular permission controls per platform
- Revoke access anytime via platform settings

### Q: What happens during a security breach?
**A:** Emergency protocols:
1. Immediate session termination
2. Vault encryption activation
3. Audit log preservation
4. Admin notification alerts
5. Step-by-step recovery guide

## 💼 Business Operations

### Q: How many platforms can I connect?
**A:**
- **Gold Tier**: All 6 platforms included
- **Recommended**: Start with 2-3, add gradually
- **Performance**: Monitor system resources
- **Scaling**: Contact for enterprise limits

### Q: Can I customize the AI's behavior?
**A:** Yes, through:
- Playbooks for brand voice
- Custom approval workflows
- Platform-specific rules
- Personalized briefing formats

### Q: What ROI can I expect?
**A:** Typical results:
- **Time Savings**: 15-20 hours/week
- **Response Time**: 80% faster customer replies
- **Lead Generation**: 2-3x increase in qualified leads
- **Content Output**: 5-10x more social media activity

## 🔍 Monitoring & Debugging

### Q: How do I check if everything is working?
**A:** Use these commands:
```bash
# System health check
python hamzai.py pulse

# View recent activities
python hamzai.py logs --tail 50

# Check platform status
python hamzai.py status

# Test specific platform
python hamzai.py test [platform]
```

### Q: Where are the logs located?
**A:**
- **System logs**: `AI_Employee_Vault/Logs/system.log`
- **Platform logs**: `AI_Employee_Vault/Logs/[platform]/`
- **Audit trail**: `AI_Employee_Vault/Done/`
- **Error logs**: `AI_Employee_Vault/Logs/errors.log`

### Q: How to enable debug mode?
**A:**
```bash
# Run with verbose logging
python orchestrator.py --daemon --debug

# Platform-specific debug
export DEBUG_PLATFORM=linkedin
python orchestrator.py --daemon
```

## 🔄 Maintenance & Updates

### Q: How often should I update?
**A:**
- **Security updates**: Immediately
- **Feature updates**: Monthly recommended
- **Major versions**: Review changelog first
- **Platform updates**: As required by API changes

### Q: What's the backup strategy?
**A:** Recommended approach:
1. Daily: Vault content (excluding sessions)
2. Weekly: Full configuration backup
3. Monthly: System state export
4. Before updates: Complete snapshot

### Q: How to migrate to a new server?
**A:** Migration steps:
1. Export vault content
2. Backup configuration files
3. Install on new server
4. Restore configurations
5. Re-authenticate platforms
6. Verify all integrations

---

## 🆘 Still Need Help?

### Support Channels
1. **Documentation**: Check specific guides in `DOCS/`
2. **Community**: GitHub Discussions
3. **Issues**: Report bugs on GitHub
4. **Email**: Support team (if subscribed)

### Emergency Contacts
- **System Down**: Follow emergency protocols in `DOCS/TROUBLESHOOTING_GUIDE.md`
- **Security Incident**: Immediate steps in security guide
- **Data Recovery**: Contact support for assistance

---

*This FAQ is updated regularly. Last revision: March 2026*