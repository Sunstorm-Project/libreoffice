        // PACK stores ZLIB-wrapped streams. Keep only enough history for
        // this file, including zlib's MIN_LOOKAHEAD, up to its normal limit.
        bool transfer251(oslFileHandle& target, bool encode, z_stream& zstream)
        {
            sal_uInt8 input[BACKUP_FILE_HELPER_BLOCK_SIZE];
            sal_uInt8 output[BACKUP_FILE_HELPER_BLOCK_SIZE];
            sal_uInt64 remaining = getPackFileSize();
            sal_uInt64 produced = 0;
            if (maFile->setPos(osl_Pos_Absolut, sal_Int64(getOffset())) != osl::File::E_None)
                return false;
            for (;;)
            {
                sal_uInt64 actual = 0;
                if (!zstream.avail_in && remaining)
                {
                    const auto n = std::min(remaining, sal_uInt64(sizeof(input)));
                    if (maFile->read(input, n, actual) != osl::File::E_None || actual != n)
                        return false;
                    remaining -= n;
                    zstream.next_in = input;
                    zstream.avail_in = n;
                }
                zstream.next_out = output;
                zstream.avail_out = sizeof(output);
                const int status = encode
                    ? deflate(&zstream, remaining ? Z_NO_FLUSH : Z_FINISH)
                    : inflate(&zstream, Z_NO_FLUSH);
                if (status != Z_OK && status != Z_STREAM_END)
                    return false;
                const sal_uInt64 n = sizeof(output) - zstream.avail_out;
                produced += n;
                if (produced > (encode ? 0xffffffffu : mnFullFileSize))
                    return false;
                if (n && (osl_writeFile(target, output, n, &actual) != osl_File_E_None || actual != n))
                    return false;
                if (status == Z_STREAM_END)
                    return !remaining && !zstream.avail_in && (encode || produced == mnFullFileSize);
            }
        }

        bool copy_stream251(oslFileHandle& target, bool encode)
        {
            if (encode && !mnFullFileSize)
                return copy_content_straight(target);
            if (!maFile || maFile->open(osl_File_OpenFlag_Read) != osl::File::E_None)
                return false;
            z_stream zstream;
            memset(&zstream, 0, sizeof(zstream));
            int bits = 10;
            while (bits < 15 && mnFullFileSize > (1u << bits) - 262u)
                ++bits;
            const int init = encode
                ? deflateInit2(&zstream, Z_BEST_COMPRESSION, Z_DEFLATED, bits, 5, Z_DEFAULT_STRATEGY)
                : inflateInit(&zstream);
            bool ok = false;
            if (init == Z_OK)
            {
                ok = transfer251(target, encode, zstream);
                const int done = encode ? deflateEnd(&zstream) : inflateEnd(&zstream);
                ok = ok && done == Z_OK;
            }
            maFile->close();
            if (!ok || !encode)
                return ok;
            // Equal lengths are the PACK format's marker for raw data.
            // For a tie write the original bytes at the same offset.
            if (zstream.total_out == mnFullFileSize)
                return osl_setFilePos(target, osl_Pos_Current, -sal_Int64(mnFullFileSize)) == osl_File_E_None
                       && copy_content_straight(target);
            mnPackFileSize = zstream.total_out;
            return true;
        }
