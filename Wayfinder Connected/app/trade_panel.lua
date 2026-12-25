	-- Wayfinder clipboard and sequential native trade searches.
	do
		local c = self.controls
		local loaded, running, waiting, cursor = nil, false, nil, 1
		local function note(text) self:SetNotice(c.pbNotice, text) end
		local function searchesBusy()
			for i in ipairs(self.slotTables) do
				local button = c["priceButton"..i]
				if button and button.label == "Searching..." then return true end
			end
			return false
		end
		local function restoreFetch()
			if loaded and loaded.fetch and self.tradeQueryRequests then
				self.tradeQueryRequests.maxFetchPerSearch=loaded.fetch
				loaded.fetch=nil
			end
		end
		local function fill()
			if running or searchesBusy() then return note("Wait for current searches.") end
			local clip = Paste() or ""
			if #clip > 100000 or clip:sub(1,9) ~= "WFSEARCH:" then return note("Copy a Wayfinder plan first.") end
			local ok,plan = pcall(dkjson.decode,clip:sub(10))
			if not ok or type(plan) ~= "table" or type(plan.urls) ~= "table" or type(plan.league) ~= "string"
				or type(plan.key) ~= "string" or not plan.key:match("^[a-z0-9%-]+$") or #plan.key > 64 then
				return note("Invalid Wayfinder plan.")
			end
			if self.pbLeague and self.pbLeague ~= "" and self.pbLeague ~= plan.league then return note("Choose the same league in PoB.") end
			local prefix = "https://www.pathofexile.com/trade2/search/poe2/"..plan.league.."/"
			local chosen = {}
			local pages=math.min(10,math.max(1,math.floor(tonumber(plan.pages) or 2)))
			local function valid(url)
				return type(url)=="string" and url:sub(1,#prefix)==prefix and url:sub(#prefix+1):match("^H4sI[%w_%-]+=*%s*$")
			end
			for i,slot in ipairs(self.slotTables) do
				local url = plan.urls[slot.slotName]
				if url and c["uri"..i] then
					if type(url) ~= "string" or url:sub(1,#prefix) ~= prefix or not url:sub(#prefix+1):match("^H4sI[%w_%-]+=*%s*$") then
						return note("Invalid PoB search.")
					end
					table.insert(chosen,{i=i,url=url,slot=slot.slotName,pages=pages})
				end
			end
			if #chosen == 0 then return note("No matching slots.") end
			for _,r in ipairs(chosen) do
				if self.resultTbl[r.i] then self:ResetResultRow(r.i) end
				c["uri"..r.i]:SetText(r.url,true)
			end
			local count=#chosen
			for n=1,count do
				local first=chosen[n]
				local more=type(plan.extra)=="table" and plan.extra[first.slot] or nil
				if type(more)=="table" then
					if #more>5 then return note("Too many search passes.") end
					for _,extra in ipairs(more) do
						if type(extra)~="table" or not valid(extra.url) then return note("Invalid search pass.") end
						table.insert(chosen,{i=first.i,url=extra.url,slot=first.slot,extra=true,
							pages=math.min(10,math.max(1,math.floor(tonumber(extra.pages) or 2)))})
					end
				end
			end
			restoreFetch()
			cursor, waiting = 1, nil
			loaded = {key=plan.key, rows=chosen,league=plan.league}
			note(#chosen.." filled. Click Price All.")
		end
		local function sendResults()
			if not loaded then return note("Fill searches first.") end
			if self.pbLeague ~= loaded.league then return note("Check league and refill.") end
			if running or searchesBusy() then return note("Wait for current searches.") end
			local rows, seen = {}, {}
			for _,r in ipairs(loaded.rows) do
				local results=r.offers or (not r.done and c["uri"..r.i].buf==r.url and self.resultTbl[r.i])
				if results then
					for _,v in ipairs(results) do
						if type(v.item_string) == "string" and v.currency and v.amount then
							local id=r.slot.."\n"..(v.trader or "").."\n"..v.item_string.."\n"..v.currency.."\n"..v.amount
							if not seen[id] then
								seen[id]=true
							table.insert(rows,{slot=r.slot,raw=v.item_string,price=v.amount,coin=v.currency,
								seller=v.trader or "",gold=v.fee or ""})
							end
						end
					end
				end
			end
			if #rows == 0 then return note("Price the filled rows first.") end
			Copy("WFPICKS:"..dkjson.encode({key=loaded.key,league=loaded.league,items=rows}))
			note(#rows.." results copied. Paste in Wayfinder.")
		end
		local function pause(msg)
			running = false
			restoreFetch()
			c.wayfinderPrice.label = "Price All"
			if msg then note(msg) end
		end
		local function advance()
			if not running or searchesBusy() or self.backoffFinish then return end
			if self.pbLeague ~= loaded.league then return pause("Stopped. Check league and refill.") end
			if (self.tradeTypeIndex or 1) ~= 1 then return pause("Select Instant buyout.") end
			if waiting then
				local status = c.pbNotice.label or ""
				if status:find("Error:",1,true) and not status:find("No Matching Results",1,true) then
					return pause() -- retain PoB's error and retry this row on resume
				end
				if c["uri"..waiting.i].buf ~= waiting.url then return pause("Row edited. Refill searches.") end
				waiting.offers=self.resultTbl[waiting.i] or {}
				waiting.done=true
				waiting = nil
				cursor = cursor + 1
			end
			local r = loaded.rows[cursor]
			if not r then
				local found = 0
				for _,entry in ipairs(loaded.rows) do
					if entry.offers and #entry.offers > 0 then found = found + 1 end
				end
				cursor = 1
				return pause(found.."/"..#loaded.rows.." passes with offers. "..(found > 0 and "Copy results." or "Try wider filters."))
			end
			if r.extra or loaded.repeating then
				if self.resultTbl[r.i] then self:ResetResultRow(r.i) end
				c["uri"..r.i]:SetText(r.url,true)
			end
			if c["uri"..r.i].buf ~= r.url then return pause("Row edited. Refill searches.") end
			local button = c["priceButton"..r.i]
			if not button or not button:IsEnabled() then return pause("Check login or row "..r.i..".") end
			if self.resultTbl[r.i] then self:ResetResultRow(r.i) end
			if self.tradeQueryRequests then
				loaded.fetch=loaded.fetch or self.tradeQueryRequests.maxFetchPerSearch
				self.tradeQueryRequests.maxFetchPerSearch=10*r.pages
			end
			waiting = r
			c.wayfinderPrice.label = "Stop "..cursor.."/"..#loaded.rows
			note("Pricing "..r.slot.." ...")
			-- Native Price Item callbacks also work on rows scrolled out of view.
			-- They check the trade URL and use PoB's normal rate-limited request queue.
			button.onClick()
		end
		local function priceAll()
			if running then return pause("Paused. Price All resumes.") end
			if not loaded then return note("Fill from Wayfinder first.") end
			if searchesBusy() then return note("Wait for current searches.") end
			if cursor==1 and not waiting and loaded.rows[1].done then
				loaded.repeating=true
				for _,r in ipairs(loaded.rows) do r.offers=nil;r.done=nil end
			end
			running = true
			advance()
		end
		c.close.x = 55
		c.wayfinderFill = new("ButtonControl"):ButtonControl({"BOTTOMLEFT",nil,"BOTTOMLEFT"},{12,-pane_margins_vertical,147,row_height},"Fill from Wayfinder",fill)
		c.wayfinderFill.tooltipText = "Replace the matching rows with the copied Wayfinder searches."
		c.wayfinderPrice = new("ButtonControl"):ButtonControl({"BOTTOMLEFT",nil,"BOTTOMLEFT"},{165,-pane_margins_vertical,102,row_height},"Price All",priceAll)
		c.wayfinderPrice.tooltipText = "Price the filled rows one at a time. Stop pauses after the current row. Keep the panel open."
		-- Only dispatch the next row while this panel is visible.
		local draw = c.wayfinderPrice.Draw
		c.wayfinderPrice.Draw = function(button,...)
			if running then advance() end
			return draw(button,...)
		end
		c.wayfinderCopy = new("ButtonControl"):ButtonControl({"BOTTOMLEFT",nil,"BOTTOMLEFT"},{273,-pane_margins_vertical,184,row_height},"Copy results for Wayfinder",sendResults)
		c.wayfinderCopy.tooltipText = "Copy item text, seller, and prices for all loaded search results to the clipboard."
	end
	-- End Wayfinder local clipboard tools.

