function custody_analysis(logPath)
% 26MSDFR022 custody-log visualization and threshold support.
% Integrity verification is intentionally performed by verify/verify.py, not here.
% Usage: custody_analysis('C:\path\to\custody.csv')

if nargin < 1
    error('Provide the path to custody.csv');
end

names = {'seq','boot_count','uptime_ms','utc_epoch','event','actor', ...
         'custody_from','custody_to','eolr_state','evidence_present', ...
         'light_mv','ax_mg','ay_mg','az_mg','reset_reason', ...
         'prev_hash','entry_hash','hmac'};

T = readtable(logPath, 'Delimiter', ',', 'ReadVariableNames', false, ...
              'TextType', 'string');
if width(T) ~= numel(names)
    error('Expected %d columns, found %d', numel(names), width(T));
end
T.Properties.VariableNames = names;

utc = datetime(double(T.utc_epoch), 'ConvertFrom', 'posixtime', 'TimeZone', 'UTC');
acc_g = sqrt(double(T.ax_mg).^2 + double(T.ay_mg).^2 + double(T.az_mg).^2) / 1000;

fig = figure('Name', 'Custody evidence timeline', 'Color', 'w');
tiledlayout(3, 1, 'TileSpacing', 'compact');

nexttile;
plot(utc, double(T.light_mv), '.-');
ylabel('LDR (mV)');
grid on;
title('Optical breach channel');

nexttile;
plot(utc, acc_g, '.-');
ylabel('|a| (g)');
grid on;
title('MPU6050-compatible acceleration magnitude (0x74 unverified)');

nexttile;
stairs(utc, double(T.eolr_state), '.-');
ylim([-0.5, 3.5]);
yticks(0:3);
yticklabels({'SHORT','CLOSED','OPEN','FAULT'});
ylabel('EOLR');
xlabel('UTC');
grid on;
title('Supervised enclosure state');

[eventNames, ~, eventIndex] = unique(T.event);
eventCounts = accumarray(eventIndex, 1);
disp(table(eventNames, eventCounts, 'VariableNames', {'Event','Count'}));

[outDir, baseName, ~] = fileparts(logPath);
if isempty(outDir)
    outDir = pwd;
end
outFile = fullfile(outDir, [baseName '_timeline.png']);
exportgraphics(fig, outFile, 'Resolution', 150);
fprintf('Wrote %s\n', outFile);
end
